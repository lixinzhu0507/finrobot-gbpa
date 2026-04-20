"""
Agent 注册表：统一管理所有子 Agent 的实例化与获取
"""
from agents.document_agent import DocumentAgent
from agents.retrieval_agent import RetrievalAgent
from agents.authorization_agent import AuthorizationAgent
from agents.compliance_agent import ComplianceAgent
from agents.data_analyst_agent import DataAnalystAgent
from agents.api_agent import ApiAgent
from agents.reasoning_agent import ReasoningAgent


class AgentRegistry:
    def __init__(self):
        self._agents: dict = {}
        self._register_defaults()

    def _register_defaults(self):
        self.register("document_agent",      DocumentAgent("document_agent"))
        self.register("retrieval_agent",     RetrievalAgent("retrieval_agent"))
        self.register("authorization_agent", AuthorizationAgent("authorization_agent"))
        self.register("compliance_agent",    ComplianceAgent("compliance_agent"))
        self.register("data_analyst_agent",  DataAnalystAgent("data_analyst_agent"))
        self.register("api_agent",           ApiAgent("api_agent"))
        self.register("reasoning_agent",     ReasoningAgent("reasoning_agent"))

    def register(self, name: str, agent) -> None:
        self._agents[name] = agent

    def get(self, name: str):
        """获取 Agent，未找到则返回 reasoning_agent 作为兜底"""
        return self._agents.get(name, self._agents["reasoning_agent"])

    def list_agents(self) -> list[str]:
        return list(self._agents.keys())
