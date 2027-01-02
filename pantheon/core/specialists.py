"""Classify the current request before any memory capture or model planning."""
import re

_HISTORY = re.compile(
    r"\b(?:recall|my notes|previous decisions?|project decisions?|past memories|our previous|my vault)\b"
    r"|历史笔记|过往记忆|以前的笔记|项目决策|回忆|查.{0,4}(?:笔记|记忆|决策)|之前.{0,8}(?:决定|聊过|说过)|本地知识库", re.I)
_REVIEW = re.compile(
    r"^\s*(?:(?:please|can you|could you)\s+)?(?:review|audit)\b|(?:请|帮我)?(?:检查|核验).{0,12}(?:改动|代码|发布)|"
    r"\b(?:independent review|audit|fact[- ]check|code review|review (?:the |this )?(?:diff|pr|code)|"
    r"pre[- ]release (?:checks?|review)|security review|verify (?:this|the) (?:statement|release)|verify (?:the |this )?claim)\b|审校|审计|独立核实|发布前检查|代码审查|审查代码|事实核查|独立审查", re.I)
_CHANGE = re.compile(r"\b(?:fix|implement|change|modify|rewrite|refactor|patch|migrate)\b|修复|修改|重构|实现|改动|迁移", re.I)
_RISK = re.compile(r"\b(?:high[- ]risk|auth(?:entication|orization)?|payment|permissions?|production|database migration|updater)\b"
                   r"|高风险|鉴权|权限|生产环境|支付|数据库迁移|升级器|自动更新", re.I)


def needs_review(content):
    change = _CHANGE.search(content)
    review = _REVIEW.search(content)
    if review and (not change or review.start() < change.start()):
        return False
    return bool(change and (_RISK.search(content) or review))


def route_mode(content, mode):
    if mode not in {"auto", "multi"} or needs_review(content):
        return mode
    if _REVIEW.search(content):
        return "role:themis"
    if _HISTORY.search(content) and not re.search(r"periodic|remind me|schedule|定时|每天|提醒|倒计时", content, re.I):
        return "role:mnemosyne"
    return mode
