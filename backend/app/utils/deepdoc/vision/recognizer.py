import logging
import os
import math
import numpy as np
import cv2
from copy import deepcopy

import onnxruntime as ort
from huggingface_hub import snapshot_download

# 修改：适配 AIT_KEEPER 的路径工具
from app.utils.path_util import PROJECT_ROOT

class Recognizer(object):
    def __init__(self, label_list, task_name, model_dir=None):
        """
        DeepDoc 模型载入器 (Recognizer)
        """
        if not model_dir:
            # 修改：使用 AIT_KEEPER 的 infra 目录存放模型
            model_dir = os.path.join(PROJECT_ROOT, "infra/res/deepdoc")
        
        model_file_path = os.path.join(model_dir, task_name + ".onnx")

        # 检查模型是否存在
        if not os.path.exists(model_file_path):
            raise ValueError(
                f"❌ 未找到模型文件: {model_file_path}\n"
                f"💡 请在项目根目录运行: python backend/download_models.py 进行预下载。"
            )

        def cuda_is_available():
            try:
                # 检查是否存在 GPU 运行环境
                import torch
                return torch.cuda.is_available()
            except Exception:
                return False

        try:
            self.run_options = ort.RunOptions()
        except AttributeError:
            self.run_options = None
            logging.warning("⚠️ 无法创建 onnxruntime.RunOptions，已跳过性能优化选项。")

        if cuda_is_available():
            options = ort.SessionOptions()
            options.enable_cpu_mem_arena = False
            cuda_provider_options = {
                "device_id": 0,
                "gpu_mem_limit": 512 * 1024 * 1024,
                "arena_extend_strategy": "kNextPowerOfTwo",
            }
            self.ort_sess = ort.InferenceSession(
                model_file_path, options=options,
                providers=['CUDAExecutionProvider'],
                provider_options=[cuda_provider_options]
            )
            if self.run_options:
                self.run_options.add_run_config_entry("memory.enable_memory_arena_shrinkage", "gpu:0")
            logging.info(f"DeepDoc Recognizer {task_name} 使用 GPU")
        else:
            self.ort_sess = ort.InferenceSession(model_file_path, providers=['CPUExecutionProvider'])
            if self.run_options:
                self.run_options.add_run_config_entry("memory.enable_memory_arena_shrinkage", "cpu")
            logging.info(f"DeepDoc Recognizer {task_name} 使用 CPU")

        self.input_names = [node.name for node in self.ort_sess.get_inputs()]
        self.output_names = [node.name for node in self.ort_sess.get_outputs()]
        self.input_shape = self.ort_sess.get_inputs()[0].shape[2:4]
        self.label_list = label_list

    @staticmethod
    def sort_Y_firstly(arr, threashold):
        arr = sorted(arr, key=lambda r: (r["top"], r["x0"]))
        for i in range(len(arr) - 1):
            for j in range(i, -1, -1):
                if abs(arr[j + 1]["top"] - arr[j]["top"]) < threashold \
                        and arr[j + 1]["x0"] < arr[j]["x0"]:
                    tmp = deepcopy(arr[j])
                    arr[j] = deepcopy(arr[j + 1])
                    arr[j + 1] = deepcopy(tmp)
        return arr

    @staticmethod
    def overlapped_area(a, b, ratio=True):
        tp, btm, x0, x1 = a["top"], a["bottom"], a["x0"], a["x1"]
        if b["x0"] > x1 or b["x1"] < x0: return 0
        if b["bottom"] < tp or b["top"] > btm: return 0
        x0_ = max(b["x0"], x0)
        x1_ = min(b["x1"], x1)
        tp_ = max(b["top"], tp)
        btm_ = min(b["bottom"], btm)
        ov = (btm_ - tp_) * (x1_ - x0_) if x1 - x0 != 0 and btm - tp != 0 else 0
        if ov > 0 and ratio:
            ov /= (x1 - x0) * (btm - tp)
        return ov

    def __call__(self, image_list, thr=0.7, batch_size=16):
        res = []
        imgs = [np.array(img) if not isinstance(img, np.ndarray) else img for img in image_list]
        
        batch_loop_cnt = math.ceil(float(len(imgs)) / batch_size)
        for i in range(batch_loop_cnt):
            start_index = i * batch_size
            end_index = min((i + 1) * batch_size, len(imgs))
            batch_image_list = imgs[start_index:end_index]
            
            # --- 简化版预处理 ---
            inputs = []
            hh, ww = self.input_shape
            for img in batch_image_list:
                h, w = img.shape[:2]
                img_proc = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img_proc = cv2.resize(img_proc.astype('float32'), (ww, hh))
                img_proc /= 255.0
                img_proc = img_proc.transpose(2, 0, 1)
                img_proc = img_proc[np.newaxis, :, :, :].astype(np.float32)
                inputs.append({self.input_names[0]: img_proc, "scale_factor": [w/ww, h/hh]})
            
            for ins in inputs:
                feeds = {k:v for k,v in ins.items() if k in self.input_names}
                if self.run_options:
                    outputs = self.ort_sess.run(None, feeds, self.run_options)[0]
                else:
                    outputs = self.ort_sess.run(None, feeds)[0]
                bb = self.postprocess(outputs, ins, thr)
                res.append(bb)
        return res

    def postprocess(self, boxes, inputs, thr):
        # YOLOv8/10 风格后处理
        boxes = np.squeeze(boxes)
        if boxes.ndim == 1:
            boxes = np.expand_dims(boxes, 0)
            
        # 智能转置：确保“类别/坐标”维在最后一维
        # 常见形状如 (15, 8400) 需要转置为 (8400, 15)
        if boxes.shape[0] < boxes.shape[1]:
            boxes = boxes.T
            
        scores = np.max(boxes[:, 4:], axis=1)
        boxes = boxes[scores > thr, :]
        scores = scores[scores > thr]
        if len(boxes) == 0: return []
        
        class_ids = np.argmax(boxes[:, 4:], axis=1)
        boxes = boxes[:, :4]
        input_shape = np.array([inputs["scale_factor"][0], inputs["scale_factor"][1], inputs["scale_factor"][0], inputs["scale_factor"][1]])
        boxes = np.multiply(boxes, input_shape, dtype=np.float32)
        
        # xywh 2 xyxy
        y = np.copy(boxes)
        y[:, 0] = boxes[:, 0] - boxes[:, 2] / 2
        y[:, 1] = boxes[:, 1] - boxes[:, 3] / 2
        y[:, 2] = boxes[:, 0] + boxes[:, 2] / 2
        y[:, 3] = boxes[:, 1] + boxes[:, 3] / 2
        
        res = []
        for i in range(len(y)):
            idx = int(class_ids[i])
            if idx < len(self.label_list):
                res.append({
                    "type": self.label_list[idx].lower(),
                    "bbox": [float(t) for t in y[i].tolist()],
                    "score": float(scores[i])
                })
        return res
