"""
Utilitarios para parsing de mensagens de chat.
Extrai codigos de rastreamento e formata mensagens.
"""

import re
from typing import Any

import structlog

logger = structlog.get_logger()

# Regex para codigos de rastreamento: [xxx] onde xxx e alfanumerico
TRACKING_CODE_PATTERN = re.compile(r"\[([a-zA-Z0-9]{2,15})\]")

# Regex para limpar tags BBCode e HTML
BBCODE_PATTERN = re.compile(
    r"\[(?:URL|USER=[^\]]*|\/?(?:B|I|U|S|CODE|QUOTE|SIZE|COLOR|FONT|LEFT|CENTER|RIGHT|IMG))[^\]]*\][^\[]*(?:\[\/[^\]]+\])?",
    re.IGNORECASE,
)
HTML_PATTERN = re.compile(r"<[^>]*>")


def extract_tracking_codes(messages: list[str | dict]) -> list[str]:
    """
    Extrai codigos de rastreamento [xxx] das mensagens.

    Args:
        messages: Lista de mensagens (strings ou dicts com campo 'text')

    Returns:
        Lista de codigos unicos encontrados (sem colchetes, lowercase)
    """
    codes = set()

    for msg in messages:
        if isinstance(msg, dict):
            text = msg.get("text", "")
        else:
            text = str(msg)

        found = TRACKING_CODE_PATTERN.findall(text)
        for code in found:
            codes.add(code.lower())

    result = list(codes)
    if result:
        logger.debug("tracking_codes_extracted", codes=result)

    return result


def clean_message_text(text: str) -> str:
    """
    Limpa texto da mensagem removendo tags BBCode e HTML.

    Args:
        text: Texto original

    Returns:
        Texto limpo
    """
    text = BBCODE_PATTERN.sub("", text)
    text = HTML_PATTERN.sub("", text)
    text = " ".join(text.split())
    return text.strip()


def format_messages_for_analysis(
    messages: list[dict[str, Any]],
    max_messages: int = 30,
) -> list[str]:
    """
    Formata mensagens do chat para analise.

    Args:
        messages: Lista de mensagens com campos text, sender_type
        max_messages: Numero maximo de mensagens a incluir

    Returns:
        Lista de strings formatadas ("TIPO: texto")
    """
    formatted = []

    for msg in messages[:max_messages]:
        text = msg.get("text", "")
        if not text or len(text) < 3:
            continue

        text = clean_message_text(text)
        if len(text) < 3:
            continue

        sender_type = msg.get("sender_type", "SISTEMA")
        formatted.append(f"{sender_type}: {text}")

    return formatted


def get_first_client_messages(
    messages: list[dict[str, Any]],
    count: int = 5,
) -> list[str]:
    """
    Retorna as primeiras mensagens do cliente.

    Args:
        messages: Lista de mensagens
        count: Numero de mensagens do cliente a retornar

    Returns:
        Lista de textos das primeiras mensagens do cliente
    """
    client_messages = []

    for msg in messages:
        if msg.get("sender_type") == "CLIENTE":
            text = msg.get("text", "")
            if text:
                client_messages.append(clean_message_text(text))
                if len(client_messages) >= count:
                    break

    return client_messages


def summarize_conversation(messages: list[dict[str, Any]]) -> str:
    """
    Cria um resumo compacto da conversa.

    Args:
        messages: Lista de mensagens

    Returns:
        Resumo da conversa (max 200 chars)
    """
    if not messages:
        return "Sem mensagens"

    client_msgs = get_first_client_messages(messages, count=2)
    if not client_msgs:
        return "Nenhuma mensagem do cliente"

    summary = " | ".join(client_msgs)
    if len(summary) > 200:
        summary = summary[:197] + "..."

    return summary
