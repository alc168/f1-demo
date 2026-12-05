{# Models land in the environment's schema (F1). Only the custom schema 'agents' is used as-is,
   so the context tables always live in the AGENTS schema regardless of environment. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name == 'agents' -%}
        agents
    {%- elif custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ target.schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
