import logging
import os
import cv2
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from app.utils.path_util import PROJECT_ROOT
from .operators import preprocess
from .postprocess import build_post_process

class TextDetector(object):
    def __init__(self, model_dir):
        from .operators import LinearResize, StandardizeImage, Permute, PadStride
        self.preprocess_ops = [
            LinearResize(target_size=[960, 960], keep_ratio=True),
            StandardizeImage(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225], is_scale=True),
            Permute(),
            PadStride(stride=32)
        ]
        self.postprocess_op = build_post_process({
            "name": "DBPostProcess", "thresh": 0.3, "box_thresh": 0.5, 
            "max_candidates": 1000, "unclip_ratio": 1.5
        })
        model_path = os.path.join(model_dir, "det.onnx")
        self.ort_sess = ort.InferenceSession(model_path, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])

    def __call__(self, img):
        im, im_info = preprocess(img, self.preprocess_ops)
        input_name = self.ort_sess.get_inputs()[0].name
        outputs = self.ort_sess.run(None, {input_name: im[np.newaxis, :].astype(np.float32)})
        post_res = self.postprocess_op({"maps": outputs[0]}, [
            [img.shape[0], img.shape[1], im_info["scale_factor"][0], im_info["scale_factor"][1]]
        ])
        return post_res[0]['points']

class TextRecognizer(object):
    def __init__(self, model_dir):
        self.postprocess_op = build_post_process({
            "name": "CTCLabelDecode", 
            "character_dict_path": os.path.join(model_dir, "ocr.res"),
            "use_space_char": True
        })
        model_path = os.path.join(model_dir, "rec.onnx")
        self.ort_sess = ort.InferenceSession(model_path, providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])

    def __call__(self, img_list):
        # 极简版批量识别
        res = []
        for img in img_list:
            img = cv2.resize(img, (320, 48))
            img = img.astype('float32').transpose((2, 0, 1)) / 255.0
            img -= 0.5
            img /= 0.5
            outputs = self.ort_sess.run(None, {self.ort_sess.get_inputs()[0].name: img[np.newaxis, :]})
            res.append(self.postprocess_op(outputs[0])[0])
        return res

class OCR(object):
    def __init__(self):
        model_dir = os.path.join(PROJECT_ROOT, "infra/res/deepdoc")
        
        # 检查关键模型文件是否存在
        if not os.path.exists(os.path.join(model_dir, "det.onnx")):
            raise ValueError(
                f"❌ 未找到 OCR 模型文件 (det.onnx) 于 {model_dir}\n"
                f"💡 请在项目根目录运行: python backend/download_models.py 进行预下载。"
            )
            
        self.detector = TextDetector(model_dir)
        self.recognizer = TextRecognizer(model_dir)

    def __call__(self, img):
        boxes = self.detector(img)
        img_crops = []
        # 简单裁剪
        for box in boxes:
            x0, y0 = np.min(box, axis=0)
            x1, y1 = np.max(box, axis=0)
            crop = img[int(y0):int(y1), int(x0):int(x1)]
            if crop.size > 0:
                img_crops.append(crop)
        
        texts = self.recognizer(img_crops)
        return list(zip([b.tolist() for b in boxes], texts))
