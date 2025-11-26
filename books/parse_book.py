import json

import snowflake
from pypdf import PdfReader
import pandas as pd
import numpy as np
import re
from snowflake.snowpark import Session

common_patterns = {
    'tighten_words': '(Привязанные слова|ПС)',
    'sign_explanation': '(Объяснение устройства знака|ОУ)',
    'big_picture': '(Большой образ|БО)',
    'small_picture': '(Малый образ|МО)',
    'conclusions': '(Общие выводы|ОВ)',
    'examples': '(Примеры гаданий)',
    'notes': '(Примечания)',
    'img_meaning': '(Речение узоров|РУ)'
}
line_patterns = {
    'beginning_9': '(Начальная [Дд]евятка|НД)',
    'second_9': '(Девятка вторая|Д2)',
    'third_9': '(Девятка третья|Д3)',
    'fourth_9': '(Девятка четвертая|Д4)',
    'fifth_9': '(Девятка пятая|Д5)',
    'top_9': '(Верхняя [Дд]евятка|ВД)',
    'beginning_6': '(Начальная [Шш]естерка|НШ)',
    'second_6': '(Шестерка вторая|Ш2)',
    'third_6': '(Шестерка третья|Ш3)',
    'fourth_6': '(Шестерка четвертая|Ш4)',
    'fifth_6': '(Шестерка пятая|Ш5)',
    'top_6': '(Верхняя [Шш]естерка|ВШ)',
    'use_9s': '(Применение [Дд]евяток|ПД)',
    'use_6s': '(Применение [Шш]естерок|ПШ)'
}
pattern_keys = tuple(list(common_patterns.keys()) + list(line_patterns))
wing_sign = re.compile(r'^(\d+) ?\| ?([\s\w]+)')

def init_patterns():
    patterns = {
        'sign': re.compile(r'Знак (\d+)\.'),
        # 'text_parts': re.compile(r'(\/ (\d+) \/ ([а-яА-Я\w\.\s\-\–]+))')
        'text_parts': re.compile(r'.*?(\/ ?(\d+) ?\/) ')
    }

    # sign patterns
    for key, value in common_patterns.items():
        patterns[key] = re.compile(r'(^{}((?!\.)( ?(\/ ?(\d+)))?|\.$))'.format(value))
        patterns[f'sign_{key}'] = re.compile(r'((\d+) \| {}((?!\.)( ?(\/ ?(\d+)))?|\.$))'.format(value))
    # line patterns
    for line_key, line_value in line_patterns.items():
        # patterns[f'{line_key}'] = re.compile(r'((\d+) \| {}([^\.]| |$)(\/ (\d+))?)'.format(line_value))
        patterns[line_key] = re.compile(r'(^{}((?!\.)( ?(\/ ?(\d+)))?|\.$))'.format(line_value))
        patterns[f'line_{line_key}'] = re.compile(r'((\d+) \| {}((?!\.)( ?(\/ ?(\d+)))?|\.$))'.format(line_value))

        for key, value in common_patterns.items():
            #patterns[f'{line_key}_{key}'] = re.compile(r'((\d+) \| {}\. ?{}((?=\.)\.|( ?(\/ ?(\d+)))?))'.format(line_value, value))
            patterns[f'{line_key}_{key}'] = re.compile(r'(^{}((?=\.)\. ?((?={}){}( ?(\/ ?(\d+)))?)))'.format(line_value, value, value))
            patterns[f'line_{line_key}_{key}'] = re.compile(r'((\d+) \| {}((?=\.)\. ?((?={}){}( ?(\/ ?(\d+)))?)))'.format(line_value, value, value))


    return patterns

def parse_line(line, patterns):
    sign = None
    topic = []
    part = []
    lines = []
    orig_line = line
    try:
        for key, pattern in patterns.items():
            match = pattern.match(line)
            if match:
                if key == 'text_parts':
                    gm = [m1 for m1 in re.finditer(pattern, line)]
                    m_len = len(gm)
                    for i in range(m_len):
                        if (i == 0) and (gm[i].regs[0][0] != gm[i].regs[1][0]):
                            # head text
                            topic.append('text')
                            lines.append(line[0:gm[i].regs[1][0]])
                            part.append(None)

                        topic.append(key)
                        part.append(gm[i].group(2))
                        if i < m_len - 1:
                            lines.append(line[gm[1].regs[0][1]:gm[i+1].regs[1][0]])
                        else:
                            lines.append(line[gm[i].regs[1][1]:])
                else:
                    topic.append(key)
                    groups_num = len(match.groups())
                    if key.startswith(pattern_keys):
                        sign = None
                    elif groups_num > 1:
                        sign = match.group(2)
                    elif  key in ['sign']:
                        sign = match.group(1)
                    else:
                        sign = None

                    if groups_num > 2:
                        part_value = match.group(groups_num)
                        part_value = 0 if part_value is None else part_value
                        part.append(part_value)
                    else:
                        part.append(0)
                    l = match.string[match.end():].strip()
                    l = 'Определение' if len(l) == 0 else l
                    lines.append(l)
                break
    except Exception as e:
        raise RuntimeError(f"An error occurred: {e}:\n\n{line}\n{pattern}")

    if len(lines) == 0:
        match = wing_sign.match(line)
        if match:
            sign = match.group(1)
            topic = ['sign']
            part = [0]
            lines = [match.group(2)]
        else:
            sign = None
            topic = ['text']
            part = [None]
            lines = [line]


    return {
        'sign': [sign],
        'topic': [topic],
        'part': [part],
        'line': [lines],
        'orig_line': [orig_line]
    }

if __name__ == '__main__':
    patterns = init_patterns()

    # Specify the path to your PDF file
    pdf_file_path = "book_of_changes_1.pdf"

    try:
        # Create a PdfReader object
        reader = PdfReader(pdf_file_path)

        # Get the number of pages in the PDF
        num_pages = len(reader.pages)
        print(f"Number of pages in the PDF: {num_pages}")

        # Extract text from all pages

        signs = {}
        all_text = ""
        curr_sign = None
        final_df = None
        for page_num in range(num_pages):
            page = reader.pages[page_num]
            page_df = pd.DataFrame({'line': page.extract_text().split('\n')})
            # page_df[['sign_num', 'sidn_name']] = page_df['line'].apply(lambda l: patterns['sign'].match(l))
            res_df = page_df.apply(lambda row: pd.DataFrame(parse_line(row['line'], patterns)), axis=1)

            res_df = pd.concat(res_df.tolist()).reset_index(drop=True)
            res_df['page_num'] = page_num
            res_df['page_line'] = res_df.index.to_series()

            if final_df is None:
                final_df = res_df
            else:
                final_df = pd.concat([final_df, res_df])

            # if page_num > 200:
            #     break

        print("\nText from all pages:")
        print(all_text)

    except FileNotFoundError:
        print(f"Error: PDF file not found at '{pdf_file_path}'")
    except Exception as e:
        print(f"An error occurred: {e}")

    final_df = final_df.explode(['topic', 'line', 'part']).reset_index(drop=True)
    final_df['forward_sign'] = final_df['sign'].ffill()
    final_df['forward_topic'] = final_df[~final_df['topic'].str.startswith('text')]['topic']
    final_df['forward_part'] = final_df['part'].ffill()
    final_df['backward_sign'] = final_df['sign'].bfill()
    final_df['backward_topic'] = final_df['topic'].shift(periods=-1)

    filtered_df = final_df[(final_df['forward_sign'] <= final_df['backward_sign']) &
             (
                 (final_df['topic'] != 'text') & (
                    (
                        final_df['backward_topic'].str.startswith('text')
                    ) |
                    (
                        final_df['backward_topic'].isin(common_patterns.keys())
                    ) |
                    (
                        (final_df['backward_topic'] == final_df['topic']) & (final_df['topic'] != 'sign')
                    )
                 ) |
                 (
                     final_df['topic'].str.startswith('text')
                 )
             )
    ]
    filtered_df['gap'] = filtered_df.index.to_series().shift(periods=-1) - filtered_df.index.to_series()
    filtered_df = filtered_df[filtered_df['gap'] == 1]
    filtered_df['sub_topic'] = filtered_df[~(filtered_df['topic'].str.startswith('text') | (filtered_df['topic'].str.startswith(pattern_keys)) | (filtered_df['topic'] == 'sign'))]['line']
    filtered_df.loc[(filtered_df['topic'].str.startswith(pattern_keys)) | (filtered_df['topic'] == 'sign'), 'sub_topic'] = 'Определение'
    filtered_df = filtered_df.replace({np.nan: None})
    filtered_df['forward_topic'] = filtered_df['forward_topic'].ffill()
    filtered_df['forward_sub_topic'] = filtered_df['sub_topic'].ffill()

    signs_df = filtered_df[filtered_df['topic'] == 'sign']
    for index, row in signs_df.iterrows():
        page_num = row['page_num']
        sign_num = row['sign']
        page = reader.pages[page_num]
        for i, image_file_object in enumerate(page.images):
            file_name = f"./images/sign-{sign_num}"
            if i > 0:
                file_name += f"-{i+1}"
            file_name += f".{image_file_object.name.split('.')[-1]}"
            image_file_object.image.save(file_name)
        page = reader.pages[page_num-1]
        for i, image_file_object in enumerate(page.images):
            file_name = f"./images/sign-draw-{sign_num}"
            if i > 0:
                file_name += f"-{i+1}"
            file_name += f".{image_file_object.name.split('.')[-1]}"
            image_file_object.image.save(file_name)

    # text_df = filtered_df.groupby(['forward_sign', 'forward_topic', 'forward_sub_topic', 'forward_part'])['line'].agg(' '.join).reset_index()
    # text_df = text_df.rename(columns={
    #     'forward_sign': 'SIGN',
    #     'forward_topic': 'TOPIC',
    #     'forward_sub_topic': 'SUB_TOPIC',
    #     'forward_part': 'PART',
    #     'line': 'CONTENT_TEXT',
    # })
    # text_df['SIGN'] = text_df['SIGN'].astype(int)
    # text_df['PART'] = text_df['PART'].astype(str)
    #
    # with open('../db/sf_connection.json', 'r') as f:
    #     sf_conf = json.load(f)
    #
    # try:
    #     sf_connection = sf_conf['snowflake_connection']
    #     # conn = snowflake.connector.connect(**sf_connection)
    #     session = Session.builder.configs(sf_connection).create()
    #
    #     boc_df = session.write_pandas(
    #         text_df,
    #         'BOOK_OF_CHANGES',
    #         auto_create_table=False,
    #         bulk_upload_chunks=True
    #     )
    # except Exception as e:
    #     print(f"An error occurred: {e}")
    # finally:
    #     if 'session' in locals() and session:
    #         session.close()
    #         print("Session closed.")