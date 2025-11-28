import random

import streamlit as st
from snowflake.core import Root # requires snowflake>=0.8.0
from snowflake.cortex import complete
from snowflake.snowpark import Session
from snowflake.snowpark.context import get_active_session
import json

def init():
    if 'sign' not in st.session_state:
        st.session_state['sign'] = {
            'ready': True
        }

    if 'hexagrams' not in st.session_state:
        with open('.\streamlit\hexagrams.json', 'r', encoding='utf-8') as f:
            hexagrams = json.load(f)
            st.session_state['hexagrams'] = hexagrams

    if 'trigrams' not in st.session_state:
        with open(r'.\streamlit\trigrams.json', 'r', encoding='utf-8') as f:
            trigrams = json.load(f)
            st.session_state['trigrams'] = trigrams

    if 'sign_id' not in st.session_state:
        st.session_state.sign_id = None

def find_sign(binary_id):
    for sign in st.session_state.hexagrams:
        if sign['binary'] == binary_id:
            res = sign.copy()
            break
    lower = binary_id[0:3]
    upper = binary_id[3:6]
    for trigram in st.session_state.trigrams:
        if trigram['binary'] == lower:
            res['lower_trigram'] = trigram.copy()
        if trigram['binary'] == upper:
            res['upper_trigram'] = trigram.copy()
    return res

def draw_sign(lines, sign):
    md_line = """
    <hr style="border: 2px solid black;">
    """
    main_col, dummy_col = st.columns([0.99, 0.01], border=False,)
    with main_col:
        for l_id in reversed(sorted(lines.keys())):
            cols = st.columns([0.2, 0.2, 0.2, 0.05, 0.15, 0.2], gap=None, border=False)
            if lines[l_id]['solid']:
                for i in range(3):
                    cols[i].markdown(md_line, unsafe_allow_html=True)
            else:
                cols[0].markdown(md_line, unsafe_allow_html=True)
                cols[2].markdown(md_line, unsafe_allow_html=True)
            if lines[l_id]['sum'] == 6:
                cols[3].markdown("**o**", unsafe_allow_html=True)
            elif lines[l_id]['sum'] == 9:
                cols[3].markdown("**x**", unsafe_allow_html=True)
            else:
                cols[3].write('')
            if sign is not None:
                if l_id == 1:
                    cols[4].markdown(f"**{sign['lower_trigram']['russian']}**", unsafe_allow_html=True)
                elif l_id == 4:
                    cols[4].markdown(f"**{sign['upper_trigram']['russian']}**", unsafe_allow_html=True)
                elif l_id == 2:
                    cols[5].markdown(
                        f"**{sign['number']}."
                        f"{sign['hexagram']['russian']}"
                        f"**",
                        unsafe_allow_html=True
                    )


def get_sign():
    if 'lines' not in st.session_state['sign']:
        st.session_state['sign']['lines'] = {}
    lines = st.session_state['sign']['lines']
    i = len(lines)
    if i < 6:
        if st.button(f"Get line {i}"):
            coins = []
            for c in range(3):
                coins.append(2 if random.randint(0, 1) == 0 else 3)
            sum_res = sum(coins)
            lines[i] = {
                'coins': coins,
                'sum': sum_res,
                'solid': True if sum_res % 2 == 1 else False,
            }
            st.session_state['sign']['lines'] = lines
            st.rerun()
    else:
        if not 'binary_id' in st.session_state['sign']['lines']:
            binary_id = ''.join(['1' if st.session_state['sign']['lines'][i]['solid'] else '0' for i in sorted(st.session_state['sign']['lines'].keys()) ])
            future_lines = {}
            for i in lines.keys():
                temp_line = lines[i].copy()
                if temp_line['sum'] == 6:
                    temp_line['solid'] = True
                    temp_line['sum'] = 7
                elif temp_line['sum'] == 9:
                    temp_line['solid'] = False
                    temp_line['sum'] = 8
                else:
                    pass
                future_lines[i] = temp_line
            future_binary_id = ''.join(['1' if future_lines[i]['solid'] else '0' for i in sorted(future_lines.keys()) ])
            if st.session_state.debug:
                st.write(f'Binary ID: {binary_id}; Future binary id: {future_binary_id}')
            if binary_id != future_binary_id:
                st.session_state.sign['future_binary_id'] = future_binary_id
                st.session_state.sign['future_lines'] = future_lines
                st.session_state.sign['future_sign'] = find_sign(future_binary_id)
            st.session_state.sign['binary_id'] = binary_id
            st.session_state.sign['sign'] = find_sign(binary_id)
            st.session_state.sign_id = st.session_state.sign['sign']['number']
            st.session_state.sign['ready'] = True

        if st.button('Reset sign'):
            st.session_state['sign'] = {
                'ready': False,
                'lines': {}
            }
            st.session_state.sign_id = None
            st.rerun()


    sign = None
    if 'sign' in st.session_state.sign:
        sign = st.session_state.sign['sign']
    draw_sign(lines, sign)

    if 'future_sign' in st.session_state.sign:
        future_sign = st.session_state.sign['future_sign']
        future_lines = st.session_state.sign['future_lines']
        st.markdown('<hr style="border: 2px solid green;">', unsafe_allow_html=True)

        draw_sign(future_lines, future_sign)

    if st.session_state['debug']:
        st.write(lines)




def main():
    init()
    st.checkbox('Debug:', key='debug', value=False)
    question = st.text_input('Enter question:')
    get_sign()
    sign_id = st.text_input('Enter sign id:', value=st.session_state.sign_id)
    if question and st.session_state['sign']['ready']:
        prompt = f"""Подготовь развернутый ответ на вопрос: "{question}" 
        Предоставь ответ в соответсвии со следующим содержимым:
        """
        df = session.sql(f"select sign, topic, sub_topic, part, content_text from public.book_of_changes where sign = '{sign_id}'")
        sign_df = df.filter(f"topic like 'sign%'")
        result = sign_df.collect()
        if st.session_state.debug:
            st.write(result)
        for row in result:
            prompt += f"""Раздел "{row['TOPIC']}", подраздел  "{row['SUB_TOPIC']}", содержимое: {row['CONTENT_TEXT']}\n"""

        if st.session_state.debug:
            st.write(prompt)

        with st.spinner("Thinking..."):
            response = complete(model='mistral-large2', prompt=prompt, session=session).replace("$", "\$")

            st.title('Response:')
            st.write(response)

    if st.session_state['debug']:
        st.write(st.session_state)

@st.cache_resource
def get_sf_session():
    with open('./db/sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    session = Session.builder.configs(sf_connection).create()
    return session

if __name__ == "__main__":

    # Debug connection
    session = get_sf_session()

    # session = get_active_session()
    root = Root(session)

    main()