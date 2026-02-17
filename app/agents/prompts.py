"""
Portuguese prompt templates for the ReportGeneratorAgent.

This module builds structured prompts for Ollama to generate
strategic business reports in Portuguese based on brewery analysis data.
"""

from typing import List, Dict, Any
from app.agents.state import RankedCity


def build_report_prompt(
    user_query: str,
    ranked_cities: List[RankedCity],
    filtered_breweries: List[Dict[str, Any]],
    analytics_metrics: Dict[str, Any]
) -> str:
    """
    Build structured Portuguese strategic report prompt.

    Ranking is based on market share (city_total / global_total).
    """

    top_cities_text = _format_top_cities(ranked_cities)
    fruit_text, non_fruit_text = _classify_breweries(filtered_breweries)
    metrics_text = _format_metrics(analytics_metrics)

    prompt = f"""
Você é um analista estratégico do mercado de cervejarias.

Gere um relatório executivo em português baseado EXCLUSIVAMENTE nos dados abaixo.

CONSULTA DO USUÁRIO:
{user_query}

MÉTRICAS GERAIS:
{metrics_text}

TOP 3 CIDADES POR PARTICIPAÇÃO NO TOTAL DE CERVEJARIAS:
{top_cities_text}

CERVEJARIAS COM INDÍCIOS DE PERFIL FRUTADO:
{fruit_text}

CERVEJARIAS SEM INDÍCIOS DE PERFIL FRUTADO:
{non_fruit_text}

INSTRUÇÕES:
- Não invente dados.
- Utilize apenas as cervejarias listadas.
- Baseie todas as conclusões nos números apresentados.
- Seja analítico, direto e orientado a decisão.

Estruture o relatório com as seções:

1. RESUMO EXECUTIVO
2. PANORAMA DAS CIDADES
3. CERVEJARIAS COM PERFIL FRUTADO
4. LACUNAS DE PORTFÓLIO
5. RECOMENDAÇÕES ESTRATÉGICAS

Gere o relatório agora:
"""

    return prompt.strip()



def _format_top_cities(ranked_cities: List[RankedCity]) -> str:
    if not ranked_cities:
        return "Nenhuma cidade encontrada."

    text = ""
    for i, city in enumerate(ranked_cities[:3], 1):
        text += (
            f"{i}. {city.city}, {city.state}\n"
            f"   - Total de cervejarias: {city.total_breweries}\n"
            f"   - Participação no total: {city.market_share:.2%}\n\n"
        )

    return text.strip()



def _classify_breweries(
    filtered_breweries: List[Dict[str, Any]]
) -> tuple[str, str]:

    fruit_forward = []
    non_fruit = []

    for brewery in filtered_breweries[:10]:
        name = brewery.get("name", "Unknown")
        portfolio = brewery.get("portfolio_summary", "Sem informação disponível")
        flavor_profile = brewery.get("flavor_profile", {})

        has_fruit = flavor_profile.get("fruit_forward", {}).get("present", False)

        if has_fruit:
            fruit_forward.append(f"- {name}: {portfolio}")
        else:
            non_fruit.append(f"- {name}: {portfolio}")

    fruit_text = (
        "\n".join(fruit_forward[:5])
        if fruit_forward
        else "Nenhuma cervejaria com evidência de perfil frutado encontrada."
    )

    non_fruit_text = (
        "\n".join(non_fruit[:5])
        if non_fruit
        else "Todas as cervejarias apresentam algum indício de perfil frutado."
    )

    return fruit_text, non_fruit_text


def _format_metrics(analytics_metrics: Dict[str, Any]) -> str:
    if not analytics_metrics:
        return "Métricas não disponíveis."

    text = (
        f"- Total de cidades analisadas: {analytics_metrics.get('total_cities', 0)}\n"
        f"- Total de cervejarias: {analytics_metrics.get('total_breweries', 0)}"
    )

    if analytics_metrics.get("top_city"):
        share = analytics_metrics.get("top_city_market_share", 0.0)
        text += (
            f"\n- Cidade com maior participação: "
            f"{analytics_metrics['top_city']} ({share:.2%})"
        )

    return text

