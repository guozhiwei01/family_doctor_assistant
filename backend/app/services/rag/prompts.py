"""
RAG prompt templates for augmented generation.
"""

from __future__ import annotations

from typing import List


def build_rag_prompt(
    question: str,
    contexts: List[str],
    prompt_version: str = "v1.0",
) -> str:
    """
    Build a RAG prompt with retrieved contexts.
    
    Args:
        question: User's question
        contexts: List of retrieved context strings
        prompt_version: Prompt template version
        
    Returns:
        Formatted prompt string
    """
    if prompt_version == "v1.0":
        return _build_prompt_v1(question, contexts)
    else:
        return _build_prompt_v1(question, contexts)


def _build_prompt_v1(question: str, contexts: List[str]) -> str:
    """
    Build prompt using v1.0 template.
    Designed for medical/health consultation context.
    """
    if not contexts:
        # No context available, use simple prompt
        return f"""请回答以下问题：

{question}

请提供专业、准确的回答。"""

    # Format contexts
    context_text = "\n\n".join([
        f"【参考资料 {i+1}】\n{ctx}"
        for i, ctx in enumerate(contexts)
    ])

    prompt = f"""你是一个专业的医疗健康助手。请基于以下参考资料回答用户的问题。

## 参考资料

{context_text}

## 用户问题

{question}

## 回答要求

1. **优先使用参考资料**：如果参考资料中包含相关信息，请基于这些信息回答
2. **标注来源**：在使用参考资料时，可以提及"根据资料显示..."
3. **补充说明**：如果参考资料不完整，可以基于你的医学知识进行补充
4. **明确限制**：如果参考资料与问题无关，请说明"提供的资料中未找到相关信息"，然后基于通用知识回答
5. **专业准确**：保持专业性，避免误导性信息
6. **就医建议**：对于严重症状，建议用户及时就医

请开始回答："""

    return prompt


def build_query_enhancement_prompt(question: str) -> str:
    """
    Build a prompt for query enhancement/rewriting.
    Useful for improving retrieval quality.
    
    Args:
        question: Original user question
        
    Returns:
        Prompt for query enhancement
    """
    prompt = f"""请将以下用户问题改写为更适合检索的查询语句。

原问题：{question}

要求：
1. 提取核心医学术语和关键词
2. 去除口语化表达
3. 保持问题的核心意图
4. 输出简洁的查询语句（不超过50字）

改写后的查询："""

    return prompt
