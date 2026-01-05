from snowflake.snowpark import Session
import json
import pandas as pd

if __name__ == '__main__':
    with open('trigrams.json', 'r', encoding="utf8") as f:
        tri_info = json.load(f)

    tri_df = pd.DataFrame(tri_info)
    tri_df['lang'] = 'ru'
    tri_df['name'] = tri_df['russian']

    with open('sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    session = Session.builder.configs(sf_connection).create()

    sf_tri_df = session.createDataFrame(tri_df[['binary', 'lang', 'name']])

    (
        sf_tri_df
        .select(
            sf_tri_df['"binary"'].alias('BINARY_SIGN'),
            sf_tri_df['"lang"'].alias('LANG_CODE'),
            sf_tri_df['"name"'].alias('SIGN_NAME'))
        .write.save_as_table('TRIGRAM_INFO', mode='overwrite')
    )

    session.close()

