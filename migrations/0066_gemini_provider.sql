-- Append-only extension adding Google Gemini, Groq Cloud, Cerebras, and OpenRouter to provider administration and LLM selection.
ALTER TABLE pii.provider_administration
    DROP CONSTRAINT provider_administration_provider_check,
    DROP CONSTRAINT provider_administration_model_id_check;
ALTER TABLE pii.provider_administration
    ADD CONSTRAINT provider_administration_provider_check
    CHECK (provider IN ('openai','anthropic','gemini','groq','cerebras','openrouter','exa','tavily','parallel','brave','perplexity','firecrawl'));
ALTER TABLE pii.provider_administration
    ADD CONSTRAINT provider_administration_model_id_check
    CHECK (model_id IS NULL OR
        (provider='openai' AND model_id IN ('gpt-6-sol','gpt-6.1-sol','gpt-6.2-sol')) OR
        (provider='anthropic' AND model_id IN ('claude-sonnet-5-5','claude-opus-5-5')) OR
        (provider='gemini' AND model_id IN (
            'gemini-3.6-flash',
            'gemini-3.5-flash',
            'gemini-3.5-flash-lite',
            'gemini-3.8-flash',
            'gemini-3.1-flash-lite',
            'gemini-2.5-flash',
            'gemini-2.5-pro',
            'gemini-2.0-flash'
        )) OR
        (provider='groq' AND model_id IN (
            'qwen/qwen3.8-27b',
            'openai/gpt-oss-120b',
            'openai/gpt-oss-20b',
            'llama-3.3-70b-versatile',
            'meta-llama/llama-4-scout-17b-16e-instruct',
            'qwen/qwen3-32b',
            'llama-3.1-8b-instant'
        )) OR
        (provider='cerebras' AND model_id IN (
            'llama-3.3-70b',
            'qwen-3-32b',
            'llama3.1-8b'
        )) OR
        (provider='openrouter' AND model_id IN (
            'nvidia/nemotron-3.5-lightning:free',
            'nvidia/nemotron-3-ultra-550b-a55b:free',
            'openrouter/free',
            'google/gemma-4-31b-it:free',
            'google/gemma-4-26b-a4b-it:free',
            'inclusionai/ling-3.2-flash:free',
            'meta-llama/llama-3.3-70b-instruct:free',
            'qwen/qwen3-32b:free',
            'google/gemini-2.5-flash-preview',
            'deepseek/deepseek-chat-v3-0324:free'
        )))
    NOT VALID;
INSERT INTO pii.provider_administration(provider)
    VALUES ('gemini'), ('groq'), ('cerebras'), ('openrouter')
    ON CONFLICT (provider) DO NOTHING;
ALTER TABLE pii.provider_credential_audit
    DROP CONSTRAINT provider_credential_audit_provider_check;
ALTER TABLE pii.provider_credential_audit
    ADD CONSTRAINT provider_credential_audit_provider_check
    CHECK (provider IN ('openai','anthropic','gemini','groq','cerebras','openrouter','exa','tavily','parallel','brave','perplexity','firecrawl'));
ALTER TABLE pii.active_llm_configuration
    DROP CONSTRAINT active_llm_configuration_provider_check;
ALTER TABLE pii.active_llm_configuration
    ADD CONSTRAINT active_llm_configuration_provider_check
    CHECK (provider IN ('openai','anthropic','gemini','groq','cerebras','openrouter'));
INSERT INTO pii.schema_migrations(version) VALUES (66) ON CONFLICT DO NOTHING;
