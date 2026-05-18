from pathlib import Path
from app.utils.path_util import PROJECT_ROOT
from app.core.logger import logger 

def load_prompt(name: str, **kwargs) -> str:
    """
    加载提示词并渲染变量占位符
    """
    prompt_path = PROJECT_ROOT / 'prompts' / f'{name}.prompt'

    if not prompt_path.exists():
        raise FileNotFoundError(f"提示词文件不存在：{prompt_path.absolute()}")

    raw_prompt = prompt_path.read_text(encoding='utf-8')

    if kwargs:
        try:
            rendered_prompt = raw_prompt.format(**kwargs)
            return rendered_prompt
        except KeyError as e:
            logger.error(f"提示词 {name} 渲染失败，缺少变量: {e}")
            return raw_prompt
            
    return raw_prompt
