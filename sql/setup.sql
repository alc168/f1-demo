-- F1 tutorial, Lesson 1: set up Snowflake.
-- Run ALL of it in a Snowsight SQL worksheet ("Run All"). It is safe to run again.
-- It only creates things whose names start with {{P}}_, and it holds PUBLIC keys only: the private keys stay on
-- this Mac, in ~/.f1-tutorial.

use role accountadmin;

-- 1. Warehouse: the compute that runs queries. X-Small is the smallest. It switches itself off after 60 seconds
--    with nothing to do, so it only uses credits while it is working.
create warehouse if not exists {{P}}_WH
  warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true initially_suspended = true
  comment = 'F1 tutorial';
alter warehouse {{P}}_WH set warehouse_size = 'XSMALL' auto_suspend = 60 auto_resume = true;
use warehouse {{P}}_WH;

-- 2. Database: where the data lives. Fivetran and dbt each create schemas (folders of tables) inside it.
create database if not exists {{P}}_DEMO comment = 'F1 tutorial';

-- 3. Roles hold permissions, and users get roles. Each job gets only what it needs (least privilege).
create role if not exists {{P}}_LOADER      comment = 'F1 tutorial: Fivetran loads raw data';
create role if not exists {{P}}_TRANSFORMER comment = 'F1 tutorial: dbt turns raw data into trusted tables';
create role if not exists {{P}}_ANALYST     comment = 'F1 tutorial: the AI agent, read-only';

grant usage, operate on warehouse {{P}}_WH to role {{P}}_LOADER;
grant usage, operate on warehouse {{P}}_WH to role {{P}}_TRANSFORMER;
grant usage on warehouse {{P}}_WH to role {{P}}_ANALYST;

-- Fivetran creates its own schemas for the raw data.
grant usage, create schema on database {{P}}_DEMO to role {{P}}_LOADER;
-- dbt reads whatever Fivetran lands, and writes its own schemas.
grant usage, create schema on database {{P}}_DEMO to role {{P}}_TRANSFORMER;
grant usage on future schemas in database {{P}}_DEMO to role {{P}}_TRANSFORMER;
grant select on future tables in database {{P}}_DEMO to role {{P}}_TRANSFORMER;
grant select on future views in database {{P}}_DEMO to role {{P}}_TRANSFORMER;
-- The analyst can look, never change anything. dbt grants it read access to its tables in Lesson 3.
grant usage on database {{P}}_DEMO to role {{P}}_ANALYST;
grant usage on schema {{P}}_DEMO.PUBLIC to role {{P}}_ANALYST;

-- 4. Users for programs, not people: they sign in with a key pair, never a password.
create user if not exists {{P}}_SVC type = service
  default_role = {{P}}_TRANSFORMER default_warehouse = {{P}}_WH
  comment = 'F1 tutorial: used by Fivetran and dbt';
alter user {{P}}_SVC set rsa_public_key = '{{SVC_PUBLIC_KEY}}';
grant role {{P}}_LOADER to user {{P}}_SVC;
grant role {{P}}_TRANSFORMER to user {{P}}_SVC;

create user if not exists {{P}}_AGENT type = service
  default_role = {{P}}_ANALYST default_warehouse = {{P}}_WH
  comment = 'F1 tutorial: the read-only AI agent';
alter user {{P}}_AGENT set rsa_public_key = '{{AGENT_PUBLIC_KEY}}';
grant role {{P}}_ANALYST to user {{P}}_AGENT;

-- Let your own admin login see everything the tutorial's roles create.
grant role {{P}}_LOADER to role sysadmin;
grant role {{P}}_TRANSFORMER to role sysadmin;
grant role {{P}}_ANALYST to role sysadmin;

-- 5. Your account identifier (not a secret). Claude reads it from this result.
select current_organization_name() || '-' || current_account_name() as account_identifier,
       current_region() as region,
       'setup done' as status;
