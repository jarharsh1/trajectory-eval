import json
from pathlib import Path

from data_generation.config import GenerationSettings, PathSettings
from data_generation.knowledge_schemas import CategoryKnowledge, ProductKnowledge


def get_product_knowledge(settings: GenerationSettings, paths: PathSettings) -> ProductKnowledge:
    """One LLM request per category; cache only validated synthetic templates."""
    cache = paths.output_dir / 'knowledge_v1'
    cache.mkdir(parents=True, exist_ok=True)
    categories = []
    for category in settings.category_distribution:
        path = cache / (category.lower().replace(' ', '_') + '.json')
        if path.exists():
            result = CategoryKnowledge.model_validate_json(path.read_text(encoding='utf-8'))
            if result.category != category:
                raise ValueError(f'Wrong category in {path}')
            print(f'Cached knowledge: {category}', flush=True)
        else:
            from trajectory_eval.llm_client import invoke_llm
            from trajectory_eval.schemas.llm_response import LLMResponse
            schema = json.dumps(CategoryKnowledge.model_json_schema())
            prompt = f'''Create synthetic product templates for TechMart, an Indian electronics retailer, in the period {settings.start_date} to {settings.end_date}.
Category must be exactly {category!r}. Return exactly 8 diverse product templates spanning relevant subcategories and price tiers. Use plausible real brands with fictional model family names, INR price ranges and realistic retailer gross margin percentages. Popularity scores are relative demand weights in (0, 1]. Do not claim prices or products are actual market data. Use no personal data. Output ONLY one JSON object matching this JSON schema, without markdown: {schema}'''
            for attempt in range(1, 4):
                print(f'LLM knowledge: {category}, attempt {attempt}', flush=True)
                response = invoke_llm(prompt)
                if not isinstance(response, LLMResponse):
                    raise RuntimeError(f'Foundry request failed for {category}: {response.error_type}')
                raw = response.content.strip()
                if raw.startswith('```'):
                    raw = raw.split('\n', 1)[1].rsplit('```', 1)[0].strip()
                try:
                    result = CategoryKnowledge.model_validate_json(raw)
                    if result.category != category:
                        raise ValueError('Wrong category')
                    if len(result.products) != 8:
                        raise ValueError('Expected exactly eight templates')
                except ValueError as exc:
                    if attempt == 3:
                        raise ValueError(f'Invalid LLM output for {category}') from exc
                    prompt += '\nYour previous answer failed validation. Return the requested JSON object with exactly 8 templates.'
                    continue
                print(f'  tokens={response.total_tokens}, estimated USD={response.cost_usd:.6f}', flush=True)
                temp = path.with_suffix('.tmp')
                temp.write_text(result.model_dump_json(indent=2), encoding='utf-8')
                temp.replace(path)
                break
        categories.append(result)
    return ProductKnowledge(categories=categories)


if __name__ == '__main__':
    get_product_knowledge(GenerationSettings(), PathSettings())
