use role accountadmin;

CREATE or replace STORAGE INTEGRATION s3_book_of_changes
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = S3
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::905418193111:role/SnowlakeIntegrationRole'
    STORAGE_AWS_EXTERNAL_ID = 'sf-orkas-book-of-changes-ext-id'
    STORAGE_ALLOWED_LOCATIONS = ('s3://orkas-sf-apps/book-of-changes/');

create role if not exists boc_admin;
grant role boc_admin to role DBA;

use role DBA;

create database if not exists BOC_DB;
grant usage on database BOC_DB to role boc_admin;

create warehouse if not exists boc_wh
warehouse_size = xsmall
auto_suspend = 300;
grant usage on warehouse boc_wh to role boc_admin;

CREATE STAGE book_of_changes_stage
    STORAGE_INTEGRATION = s3_book_of_changes
    URL = 's3://orkas-sf-apps/book-of-changes/'
    DIRECTORY = (ENABLE = TRUE);

list @book_of_changes_stage;

create table if not exists PUBLIC.book_of_changes (
    sign int not null,
    topic string not null,
    sub_topic string not null,
    part string not null default '0',
    content_text text
);

drop table if exists PUBLIC.book_of_changes;

grant select, update, delete, insert on table PUBLIC.book_of_changes to role boc_admin;


