-- F1 tutorial: remove what the tutorial created in Snowflake.
-- Run ALL of it in a Snowsight SQL worksheet ("Run All"). It is safe to run again.
-- Written by `bin/f1 remove` from the install record: it lists only objects the tutorial created, all named
-- {{P}}_..., and nothing else. Dropping the database also drops every table Fivetran and dbt put in it.

use role accountadmin;

{{DROPS}}

select 'teardown done' as status;
