import asyncio
import os
from typing import List, Any
from app.core.logger import logger

try:
    from langchain_mcp_adapters.tools import load_mcp_tools
except ImportError:
    logger.warning("未安装 langchain-mcp-adapters，MCP 功能将受限。请运行: pip install langchain-mcp-adapters")
    load_mcp_tools = None

class MCPManager:
    """
    管理 MCP (Model Context Protocol) 外部服务器及其工具
    """
    
    @staticmethod
    async def get_external_tools() -> List[Any]:
        """
        从配置的 MCP 服务器中动态加载工具。
        """
        if not load_mcp_tools:
            return []
            
        # 尝试从 mcp 库引入必要的参数类
        try:
            from mcp import StdioServerParameters
        except ImportError:
            logger.error("[MCP] 缺少基础依赖 'mcp'，请运行: pip install mcp")
            return []

        tools = []
        
        # 确保授权目录存在
        storage_path = "/app/storage"
        if not os.path.exists(storage_path):
            try:
                os.makedirs(storage_path, exist_ok=True)
                logger.info(f"[MCP] 已自动创建存储目录: {storage_path}")
            except Exception as e:
                logger.warning(f"[MCP] 创建存储目录失败: {e}")
        
        # MCP 服务器配置列表
        # 【重要】：当前 Docker 容器内 Node.js 版本为 v12，不支持 ES Module 语法
        # @modelcontextprotocol/server-filesystem 要求 Node >= 18
        # 升级容器 Node.js 后取消注释即可激活
        # mcp_servers = [
        #     {
        #         "name": "LocalFileSystem",
        #         "command": "npx", 
        #         "args": ["-y", "@modelcontextprotocol/server-filesystem", "/app/storage"]
        #     }
        # ]
        mcp_servers = []
        
        for server in mcp_servers:
            try:
                # StdioConnection 是 TypedDict，从 sessions 模块导入
                from langchain_mcp_adapters.sessions import StdioConnection
                server_params = StdioConnection(
                    transport="stdio",
                    command=server["command"],
                    args=server.get("args", [])
                )
                
                # session 是必填的第一个位置参数，传 None 让库自动管理会话
                server_tools = await load_mcp_tools(None, connection=server_params)
                
                tools.extend(server_tools)
                logger.info(f"[MCP] 成功从 {server['name']} 加载工具: {len(server_tools)} 个")
            except Exception as e:
                logger.error(f"[MCP] 加载服务器 {server['name']} ({server['command']}) 失败: {e}")
                
        return tools
