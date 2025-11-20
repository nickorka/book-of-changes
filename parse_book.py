from pypdf import PdfReader
import pandas as pd
import re

common_patterns = {
    'tighten_words': '(Привязанные слова|ПС)',
    'sign_explanation': '(Объяснение устройства знака|ОУ)',
    'big_picture': '(Большой образ|БО)',
    'small_picture': '(Малый образ|МО)',
    'conclusions': '(Общие выводы|ОВ)',
    'examples': '(Примеры гаданий)',
    'notes': '(Примечания)',
    'use_9s': '(Применение [Дд]евяток|ПД)',
    'use_6s': '(Применение [Шш]естерок|ПШ)',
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
    'top_6': '(Верхняя [Шш]естерка|ВШ)'
}

def init_patterns():
    patterns = {
        'sign': re.compile(r'Знак (\d+)\.'),
        # 'text_parts': re.compile(r'(\/ (\d+) \/ ([а-яА-Я\w\.\s\-\–]+))')
        'text_parts': re.compile(r'.*?(\/ (\d+) \/) ')
    }

    # sign patterns
    for key, value in common_patterns.items():
        patterns[key] = re.compile(r'^{}$'.format(value))
        patterns[f'sign_{key}'] = re.compile(r'((\d+) \| {}( \/ (\d+))?)'.format(value))
    # line patterns
    for line_key, line_value in line_patterns.items():
        patterns[f'{line_key}'] = re.compile(r'((\d+) \| {}([^\.]| |$)(\/ (\d+))?)'.format(line_value))
        for key, value in common_patterns.items():
            patterns[f'{line_key}_{key}'] = re.compile(r'((\d+) \| {}\. ?{} ?(\/ (\d+))?)'.format(line_value, value))

    return patterns

def parse_line(line, patterns):
    sign = None
    topic = []
    part = []
    lines = []
    orig_line = line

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
                # l_num = len(lines)
                # sign = [None] * l_num
                # orig_line = orig_line * l_num
            else:
                topic.append(key)
                if key in ['sign']:
                    sign = match.group(1)
                elif  key in common_patterns:
                    sign = None
                else:
                    sign = match.group(2)

                if len(match.groups()) == 4:
                    part.append(match.group(4))
                elif len(match.groups()) == 5:
                    part.append(match.group(5))
                else:
                    part.append(None)
                lines.append(match.string[match.end():].strip())
            break

    if len(lines) == 0:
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
    pdf_file_path = "./books/book_of_changes_1.pdf"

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

            if final_df is None:
                final_df = pd.concat(res_df.tolist()).reset_index(drop=True)
            else:
                final_df = pd.concat([final_df, pd.concat(res_df.tolist()).reset_index(drop=True)])

            if page_num > 200:
                break


            # for i, image_file_object in enumerate(page.images):
            #     file_name = f"./images/page-{page_num+1}-image-{i+1}-{image_file_object.name}"
            #     image_file_object.image.save(file_name)

        print("\nText from all pages:")
        print(all_text)

    except FileNotFoundError:
        print(f"Error: PDF file not found at '{pdf_file_path}'")
    except Exception as e:
        print(f"An error occurred: {e}")

    final_df = final_df.explode(['topic', 'line', 'part']).reset_index(drop=True)
    final_df['forward_sign'] = final_df['sign'].ffill()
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
                    )
                 ) |
                 (
                     final_df['topic'].str.startswith('text')
                 )
             )
    ]
    final_df.drop(columns=['bachward_topic'], inplace=True)