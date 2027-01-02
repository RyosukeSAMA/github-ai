"""Workspace capabilities shared by CLI, Web and SDK."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pantheon.core.budgets import BudgetStore
from pantheon.core.channels import ChannelStore
from pantheon.core.credentials import CredentialStore
from pantheon.core.delivery import DeliveryStore
from pantheon.core.extensions import MCPError, MCPManager, PluginStore, SkillStore
from pantheon.core.media import MediaService
from pantheon.core.memory import MemoryStore, detect_memory_candidate, normalize_memory_role
from pantheon.core.paths import DataPaths
from pantheon.core.project import ProjectStore
from pantheon.core.readiness import ReadinessStore
from pantheon.core.scheduler import ChronosScheduler
from pantheon.core.tasks import TaskStore


class WorkspaceServices:
    def __init__(self, paths: DataPaths) -> None:
        self.paths = paths
        self.project = ProjectStore(paths.state / 'project.sqlite', paths.workspace)
        self.delivery = DeliveryStore(self)
        self.credentials = CredentialStore(paths.env)
        self.budget = BudgetStore(paths.state / 'budgets.sqlite')
        self.tasks = TaskStore(paths.state / 'tasks.sqlite')
        self.readiness = ReadinessStore(paths.state / 'readiness.sqlite')
        self.media = MediaService(self)
        self.channels = ChannelStore(self)
        self.memory = MemoryStore(paths.state / 'memory.sqlite')
        self.skills = SkillStore(paths.state / 'skills', legacy_path=paths.state / 'skills.json')
        self.plugins = PluginStore(paths.state / 'plugins.json')
        self.mcp = MCPManager(paths.state / 'mcp_servers.json', env_lookup=self.env_value)
        self.scheduler = ChronosScheduler(paths.state / 'chronos_jobs.json')
        self.approval_handler: Callable[[dict[str, Any]], bool] | None = None

    def env_value(self, name: str) -> str:
        return self.credentials.get(name)

    def memory_context(self, content: str, role: str):
        return self.memory.context_block(content, role=role)

    def process_input(self, content: str, mode="auto") -> dict[str, list]:
        if mode == 'role:themis' or (mode == 'role:mnemosyne' and content.startswith('/')):
            return {'saved': [], 'suggestions': []}
        detected = detect_memory_candidate(content)
        if not detected:
            return {'saved': [], 'suggestions': []}
        values = {key: detected[key] for key in ('content', 'kind', 'source', 'role')}
        if detected['action'] == 'save':
            return {'saved': [self.memory.add(**values)], 'suggestions': []}
        suggestion = self.memory.suggest(**values, reason=detected['reason'])
        return {'saved': [], 'suggestions': [suggestion] if suggestion.get('status') == 'pending' else []}

    def capture_result(self, task: str, result: dict, mode: str) -> None:
        if mode in {'role:themis', 'role:mnemosyne'} or any(
            (s.get('role') if isinstance(s, dict) else getattr(s, 'role', None)) in {'themis','mnemosyne'}
            for s in result.get('steps', [])
        ):
            return
        settings = self.memory.settings()
        content = str(result.get('content') or '').strip()
        if not settings['enabled'] or not settings['auto_capture'] or not content:
            return
        clean_mode = (mode or '').strip().lower()
        role = clean_mode.removeprefix('role:').strip()
        if role in {'chronos', 'iris', 'mnemosyne'}:
            return
        scope = normalize_memory_role(role)
        # Only orchestration modes may publish summaries to every role.
        if not scope and clean_mode not in {'auto', 'multi'}:
            return
        summary = f"Task: {task.strip()[:500]}\nResult: {' '.join(content.split())[:1000]}"
        self.memory.add(summary, kind='task', source='auto', role=scope)

    def execute_tool(self, call: dict[str, Any], *, role_name: str = '', on_event=None):
        server_id, tool_name = str(call.get('server_id') or ''), str(call.get('tool') or '')
        policy = self.mcp.agent_tool_policy(server_id, tool_name, role_name)
        if policy.get('approval') == 'ask':
            payload = {**call, 'role': role_name, 'risk': policy.get('tool', {}).get('risk', 'unknown'),
                       'server_name': policy.get('server_name') or server_id}
            if self.approval_handler is None:
                raise MCPError('This tool needs approval. Use the interactive CLI/Web or set a SDK approval handler.')
            if not self.approval_handler(payload):
                raise MCPError('MCP tool call was denied by the user')
        return self.mcp.call_tool(server_id, tool_name, call.get('arguments') or {})

    def attach(self, pantheon: Any) -> None:
        hermes = pantheon.hermes
        self.media.connection_provider = lambda: pantheon.config
        hermes.attachment_processor = self.media.understand
        hermes.media_context_provider = self.media.agent_context
        hermes.image_generator = self.media.generate_image
        hermes.memory_context_provider = self.memory_context
        hermes.project_context_provider = self.project.context_block
        hermes.skill_context_provider = self.skills.context_block
        hermes.skill_catalog_provider = self.skills.catalog_for_roles
        hermes.skill_lookup_provider = self.skills.get
        hermes.plugin_context_provider = self.plugins.context_block
        hermes.mcp_context_provider = self.mcp.agent_context
        hermes.mcp_tool_executor = self.execute_tool
        hermes.parallel_workers = self.readiness.preference('parallel_workers', 3)
        hermes.replan_attempts = self.readiness.preference('replan_attempts', 1)
        hermes.parallel_policy = self.parallel_safe
        vault = pantheon.get_role('mnemosyne')
        if vault is not None:
            vault.memory = self.memory
            vault.project = self.project
        review = pantheon.get_role('themis')
        if review is not None:
            review.project = self.project
            review.paths = self.paths
        chronos = pantheon.get_role('chronos')
        if chronos is not None:
            chronos.config['scheduler'] = self.scheduler

    def parallel_safe(self, role_name: str) -> bool:
        if role_name in {'chronos', 'iris'} or role_name == 'apollo' and self.media.configured(self.media.settings()['image_provider']):
            return False
        _context, tools = self.mcp.agent_context('', role_name)
        return all(tool.get('risk') == 'read' and tool.get('approval') != 'ask' for tool in tools)

    def workflow_policy(self) -> dict:
        return {'parallel_workers': self.readiness.preference('parallel_workers', 3),
                'replan_attempts': self.readiness.preference('replan_attempts', 1)}

    def save_workflow_policy(self, parallel_workers: int, replan_attempts: int):
        if type(parallel_workers) is not int or not 1 <= parallel_workers <= 4:
            raise ValueError('Choose 1–4 simultaneous independent steps')
        if type(replan_attempts) is not int or not 0 <= replan_attempts <= 2:
            raise ValueError('Choose 0–2 bounded recovery attempts')
        self.readiness.set_preference('parallel_workers', parallel_workers)
        self.readiness.set_preference('replan_attempts', replan_attempts)
        return self.workflow_policy()
