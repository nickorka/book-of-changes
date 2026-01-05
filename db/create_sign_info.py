from snowflake.snowpark import Session
import json
import pandas as pd

if __name__ == '__main__':
    with open('hexagrams.json', 'r', encoding="utf8") as f:
        hex_info = json.load(f)

    for hex in hex_info:
        hex['lang'] = 'ru'
        hex['name'] = hex['hexagram']['russian']

    signs_df = pd.DataFrame(hex_info)

    with open('sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    session = Session.builder.configs(sf_connection).create()

    sf_signs_df = session.createDataFrame(signs_df[['number', 'binary', 'lang', 'name']])

    sql = """
          with sign_info as (
              select SIGN,
                     TOPIC,
                     SUB_TOPIC,
                     PART,
                     regexp_replace(CONTENT_TEXT, '^\s*' || SUB_TOPIC || '\s*') as CLEAN_TEXT,
                     CONTENT_TEXT
              from BOOK_OF_CHANGES
              where (
                  TOPIC like '%sign_explanation'
                      or
                  TOPIC = 'sign'
                  )
--      and SUB_TOPIC in ('Определение', 'Исходный смысл', 'Сводные толкования')
                and SUB_TOPIC in ('Определение', 'Исходный смысл')
                and SUB_TOPIC <> CONTENT_TEXT
          ), dist_info as (
              select distinct SIGN, SUB_TOPIC, PART, CLEAN_TEXT
              from sign_info
          ), part_info as (select SIGN,
                                  PART,
                                  listagg(CLEAN_TEXT, '<br/>\n') within group ( order by
              case SUB_TOPIC
              when 'Определение' then 1
              when 'Исходный смысл' then 2
              when 'Сводные толкования' then 3
              else 99
          end) as PART_INFO
                 from dist_info
                 group by SIGN, PART)
          select SIGN, listagg(
                  '### ' ||
                  case PART
                      when 0 then 'Общее значение'
                      else 'Значение ' || PART
                      end || ':\n' || PART_INFO
              , '<br/>\n') within group ( order by PART ) as SIGN_INFO
          from part_info
          group by SIGN"""

    sings_info_df = session.sql(sql)

    sings_info_df = sf_signs_df.join(
        sings_info_df,
        sf_signs_df['"number"'] == sings_info_df['SIGN'])

    (
        sings_info_df
        .select(
            sings_info_df.SIGN,
            sings_info_df['"binary"'].alias('BINARY_SIGN'),
            sings_info_df['"lang"'].alias('LANG_CODE'),
            sings_info_df['"name"'].alias('SIGN_NAME'),
            sings_info_df.SIGN_INFO)
        .write.save_as_table('SIGNS_INFO', mode='overwrite')
    )

    session.close()

