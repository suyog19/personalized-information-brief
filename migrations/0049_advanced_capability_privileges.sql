-- Reapplied after broad bootstrap grants and migration 0046's baseline revokes.
GRANT UPDATE(enable_world_knowledge,enable_attention_intelligence,
    enable_personalized_research,enable_feedback_adaptation)
ON pii.admin_capabilities TO pii_app;
INSERT INTO pii.schema_migrations(version) VALUES (49) ON CONFLICT DO NOTHING;
