from pypdf import PdfReader
import pandas as pd
import re

def init_patterns():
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
        'third_9': '(Девятка третья|ДЗ)',
        'fourth_9': '(Девятка четвертая|Д4)',
        'fifth_9': '(Девятка пятая|Д5)',
        'top_9': '(Верхняя [Дд]евятка|ВД)',
        'beginning_6': '(Начальная [Шш]естерка|НШ)',
        'second_6': '(Шестерка вторая|Ш2)',
        'third_6': '(Шестерка третья|ШЗ)',
        'fourth_6': '(Шестерка четвертая|Ш4)',
        'fifth_6': '(Шестерка пятая|Ш5)',
        'top_6': '(Верхняя [Шш]естерка|ВШ)'
    }
    patterns = {
        'sign': re.compile('Знак (\d+)\.'),
        'text_parts': re.compile('(\/ (\d+) \/ ([\w| ]+))')
    }

    # sign patterns
    for key, value in common_patterns.items():
        patterns[f'sign_{key}'] = re.compile(f'((\d+) \| {value}( \/ (\d+))?)')
    # line patterns
    for line_key, line_value in line_patterns.items():
        patterns[f'{line_key}'] = re.compile(f'((\d+) \| {line_value}([^\.]| |$)(\/ (\d+))?)')
        for key, value in common_patterns.items():
            patterns[f'{line_key}_{key}'] = re.compile(f'((\d+) \| {line_value}\. ?{value} ?(\/ (\d+))?)')

    return patterns

def parse_line(line, patterns):
    sign = []
    topic = []
    part = []
    lines = []
    orig_line = [line]

    for key, pattern in patterns.items():
        match = pattern.match(line)
        if match:
            topic.append(key)
            if key == 'text_parts':
                for m in re.finditer(pattern, line):
                    part.append(m.group(2))
                    lines.append(m.group(3))
                l_num = len(lines)
                topic = topic * l_num
                sign = [None] * l_num
                orig_line = orig_line * l_num
            else:
                if key in ['sign']:
                    sign.append(match.group(1))
                else:
                    sign.append(match.group(2))
                if len(match.groups()) == 4:
                    part.append(match.group(4))
                elif len(match.groups()) == 5:
                    part.append(match.group(5))
                else:
                    part.append(None)
                lines.append(match.string[match.end():].strip())
            break

    if len(lines) == 0:
        sign = [None]
        topic = ['text']
        part = [None]
        lines = [line]


    return {
        'sign': sign,
        'topic': topic,
        'part': part,
        'line': lines,
        'orig_line': orig_line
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



            # for i, image_file_object in enumerate(page.images):
            #     file_name = f"./images/page-{page_num+1}-image-{i+1}-{image_file_object.name}"
            #     image_file_object.image.save(file_name)

        print("\nText from all pages:")
        print(all_text)

    except FileNotFoundError:
        print(f"Error: PDF file not found at '{pdf_file_path}'")
    except Exception as e:
        print(f"An error occurred: {e}")