{% macro as_timestamp(column_name) -%}
nullif({{ column_name }}::text, '')::timestamp
{%- endmacro %}

{% macro as_integer(column_name) -%}
nullif({{ column_name }}::text, '')::integer
{%- endmacro %}

{% macro as_numeric(column_name, precision=14, scale=2) -%}
nullif({{ column_name }}::text, '')::numeric({{ precision }}, {{ scale }})
{%- endmacro %}
