from langchain_core.tools import tool
from typing import Optional
from app.core.logger import logger

@tool
def get_order_status(order_id: str) -> str:
    """
    根据订单号查询订单状态、物流信息及预计到达时间。
    """
    logger.info(f"[Skill: OrderManager] 查询订单: {order_id}")
    
    # 模拟业务数据库查询
    mock_db = {
        "12345": {"status": "待发货", "info": "您的订单已拣货完成，预计今天下午发出。"},
        "67890": {"status": "运输中", "info": "顺丰速运：SF123456789，已到达杭州集散中心。"},
        "88888": {"status": "已签收", "info": "订单已于昨天 18:30 签收，签收人：本人。"}
    }
    
    result = mock_db.get(order_id)
    if result:
        return f"订单号 {order_id} 当前状态: {result['status']}\n详情: {result['info']}"
    else:
        return f"未找到订单号 {order_id} 的相关记录，请核对后重试。"
