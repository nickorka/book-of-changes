import streamlit as st
import random
from boc_helper import donate
from app import get_sf_session


def find_sign(binary_id):
    for sign in st.session_state.hexagrams:
        if sign['BINARY_SIGN'] == binary_id:
            res = sign.copy()
            break
    lower = binary_id[0:3]
    upper = binary_id[3:6]
    # for trigram in st.session_state.trigrams:
    #     if trigram['BINARY_SIGN'] == lower:
    #         res['lower_trigram'] = trigram.copy()
    #     if trigram['BINARY_SIGN'] == upper:
    #         res['upper_trigram'] = trigram.copy()
    res['lower_trigram'] = st.session_state.trigrams[lower]
    res['upper_trigram'] = st.session_state.trigrams[upper]
    return res

def create_sign_by_id(sign_id, future_sign_id=0):

    get_haxagrams_by_id(sign_id, None if future_sign_id==0 else future_sign_id)

    sign_dict = {}
    for hex in st.session_state.hexagrams:
        sign = find_sign(hex['BINARY_SIGN'])
        lines = {}
        for i, digit in enumerate(list(hex['BINARY_SIGN'])):
            lines[i] = {
                'sum': 0,
                'solid': digit == '1'
            }

        # st.write(sign)
        if sign['SIGN'] == sign_id:
           sign_dict.update({
                'sign': sign,
                'lines': lines,
                'binary_id': hex['BINARY_SIGN']
            })
           st.session_state.sign_id = sign_id
        else:
            sign_dict.update({
                'future_sign': sign,
                'future_lines': lines,
                'future_binary_id': hex['BINARY_SIGN']
            })

    if future_sign_id != 0:
        # adjust sign lines sums
        for id, line in sign_dict['lines'].items():
            if line['solid'] != sign_dict['future_lines'][id]['solid']:
                if line['solid']:
                    line['sum'] = 9
                else:
                    line['sum'] = 6


    st.session_state['sign'] = sign_dict
    st.session_state['sign']['ready'] = True
    st.session_state['result_ready'] = False

def draw_sign(lines, sign):
    md_line = """
    <hr style="border: 2px solid black;">
    """
    main_col, dummy_col = st.columns([0.99, 0.01], border=False,)
    with main_col:
        for l_id in reversed(sorted(lines.keys())):
            # cols = st.columns([0.2, 0.2, 0.2, 0.05, 0.15, 0.2], gap=None, border=False)
            cols = st.columns([0.45, 0.05, 0.25, 0.25], gap=None, border=False)
            if lines[l_id]['solid']:
                cols[0].image('assets/yan.png', use_container_width=True)
            else:
                cols[0].image('assets/ying.png', use_container_width=True)
            if lines[l_id]['sum'] == 6:
                cols[1].markdown("**o**", unsafe_allow_html=True)
            elif lines[l_id]['sum'] == 9:
                cols[1].markdown("**x**", unsafe_allow_html=True)
            else:
                cols[1].write('')
            if sign is not None:
                if l_id == 1:
                    cols[2].markdown(f"**{sign['lower_trigram']}**", unsafe_allow_html=True)
                elif l_id == 4:
                    cols[2].markdown(f"**{sign['upper_trigram']}**", unsafe_allow_html=True)
                elif l_id == 2:
                    with cols[3].popover(
                        f"**{sign['SIGN']}."
                        f"{sign['LANG_SIGN_NAME']}"
                        f"**"
                    ):
                        st.markdown(sign['LANG_SIGN_INFO'].replace('<br/>', '\n'))

def get_haxagrams_by_id(sign_id, future_sign_id = None):
    session = get_sf_session()
    lang = st.session_state['curr_lang']

    sign_arr = [str(sign_id)]
    if (future_sign_id is not None) and (sign_id != future_sign_id):
        sign_arr.append(str(future_sign_id))
    signs_str = ",".join(sign_arr)
    expected_count = len(sign_arr)

    df = session.sql(f"""
        SELECT SIGN, BINARY_SIGN, SIGN_NAME AS LANG_SIGN_NAME, SIGN_INFO AS LANG_SIGN_INFO
        FROM SIGNS_INFO
        WHERE LANG_CODE = '{lang}' AND SIGN IN ({signs_str})
    """).to_pandas()

    if len(df) < expected_count:
        session.sql(f"""
            INSERT INTO SIGNS_INFO (SIGN, BINARY_SIGN, LANG_CODE, SIGN_NAME, SIGN_INFO)
            SELECT ru.SIGN, ru.BINARY_SIGN, '{lang}',
                   SNOWFLAKE.CORTEX.TRANSLATE(ru.SIGN_NAME, 'ru', '{lang}'),
                   SNOWFLAKE.CORTEX.TRANSLATE(ru.SIGN_INFO, 'ru', '{lang}')
            FROM SIGNS_INFO ru
            LEFT JOIN SIGNS_INFO existing
                ON existing.SIGN = ru.SIGN AND existing.LANG_CODE = '{lang}'
            WHERE ru.LANG_CODE = 'ru' AND ru.SIGN IN ({signs_str})
              AND existing.SIGN IS NULL
        """).collect()
        df = session.sql(f"""
            SELECT SIGN, BINARY_SIGN, SIGN_NAME AS LANG_SIGN_NAME, SIGN_INFO AS LANG_SIGN_INFO
            FROM SIGNS_INFO
            WHERE LANG_CODE = '{lang}' AND SIGN IN ({signs_str})
        """).to_pandas()

    st.session_state['hexagrams'] = df.to_dict('records')

def get_haxagrams(binary_id, future_binary_id = None):
    session = get_sf_session()
    lang = st.session_state['curr_lang']

    bin_arr = [binary_id]
    if binary_id != future_binary_id:
        bin_arr.append(future_binary_id)
    bin_arr_str = "','".join(bin_arr)
    expected_count = len(bin_arr)

    df = session.sql(f"""
        SELECT SIGN, BINARY_SIGN, SIGN_NAME AS LANG_SIGN_NAME, SIGN_INFO AS LANG_SIGN_INFO
        FROM SIGNS_INFO
        WHERE LANG_CODE = '{lang}' AND BINARY_SIGN IN ('{bin_arr_str}')
    """).to_pandas()

    if len(df) < expected_count:
        session.sql(f"""
            INSERT INTO SIGNS_INFO (SIGN, BINARY_SIGN, LANG_CODE, SIGN_NAME, SIGN_INFO)
            SELECT ru.SIGN, ru.BINARY_SIGN, '{lang}',
                   SNOWFLAKE.CORTEX.TRANSLATE(ru.SIGN_NAME, 'ru', '{lang}'),
                   SNOWFLAKE.CORTEX.TRANSLATE(ru.SIGN_INFO, 'ru', '{lang}')
            FROM SIGNS_INFO ru
            LEFT JOIN SIGNS_INFO existing
                ON existing.SIGN = ru.SIGN AND existing.LANG_CODE = '{lang}'
            WHERE ru.LANG_CODE = 'ru' AND ru.BINARY_SIGN IN ('{bin_arr_str}')
              AND existing.SIGN IS NULL
        """).collect()
        df = session.sql(f"""
            SELECT SIGN, BINARY_SIGN, SIGN_NAME AS LANG_SIGN_NAME, SIGN_INFO AS LANG_SIGN_INFO
            FROM SIGNS_INFO
            WHERE LANG_CODE = '{lang}' AND BINARY_SIGN IN ('{bin_arr_str}')
        """).to_pandas()

    st.session_state['hexagrams'] = df.to_dict('records')


def get_sign():
    if 'lines' not in st.session_state['sign']:
        st.session_state['sign']['lines'] = {}
    lines = st.session_state['sign']['lines']
    i = len(lines)
    if i < 6:
        if st.button(int_msgs['tit_build_line_x'].format(i+1)):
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
            if 'hexagrams' not in st.session_state:
                get_haxagrams(binary_id, future_binary_id)
            if st.session_state.debug:
                st.write(f'Binary ID: {binary_id}; Future binary id: {future_binary_id}')
            if binary_id != future_binary_id:
                st.session_state.sign['future_binary_id'] = future_binary_id
                st.session_state.sign['future_lines'] = future_lines
                st.session_state.sign['future_sign'] = find_sign(future_binary_id)
            st.session_state.sign['binary_id'] = binary_id
            st.session_state.sign['sign'] = find_sign(binary_id)
            st.session_state.sign_id = st.session_state.sign['sign']['SIGN']
            st.session_state.sign['ready'] = True

        if st.button(int_msgs['tit_reset_hex']):
            st.session_state['sign'] = {
                'ready': False,
                'lines': {}
            }
            st.session_state.sign_id = None
            st.session_state.manual_sign_id = None
            st.session_state['result_ready'] = False
            st.session_state['question'] = None
            if 'hexagrams' in st.session_state:
                del st.session_state['hexagrams']
            if 'answer' in st.session_state:
                del st.session_state['answer']
            st.rerun()

    if st.session_state['debug']:
        st.write(lines)

if __name__ == '__main__':
    # session variables
    if 'sign' in st.session_state:
        st.session_state['sign'] = st.session_state.sign
    future_sign_id = 0
    if 'future_sign' in st.session_state.sign:
        future_sign_id = st.session_state.sign['future_sign']['SIGN']
    if 'curr_lang' is st.session_state:
        st.session_state['curr_lang'] = st.session_state.curr_lang
    if 'question' not in st.session_state:
        st.session_state['question'] = None
    else:
        st.session_state['question'] = st.session_state.question

    int_msgs = st.session_state.interface_msgs

    st.html("""
<style>
/* This targets elements inside the main app view, for general app background use .stAppViewContainer */
.st-key-my_main_container {
    background-color: rgba(255, 255, 255, 0.8);
    padding: 20px;
    border-radius: 10px;
}
.st-key-out_container {
    background-color: rgba(255, 255, 255, 0.5);
    padding: 20px;
    border-radius: 10px;
}
</style>
""")

    with st.container(key='out_container'):
        with st.container(key='my_main_container'):
            st.markdown(int_msgs['page_question_instruction_part_3'].format(int_msgs["tit_get_answer"]))

            with st.popover(int_msgs['page_question_instruction_part_1']):
                st.markdown(int_msgs['page_question_instruction_part_2'], unsafe_allow_html=True)

            # st.text_input('Enter question:', key='question')
            if q := st.text_input(label='', placeholder=int_msgs['tit_enter_question'], value=st.session_state['question'] or ''):
                st.session_state['question'] = q
            build_hex, hex_id = st.tabs([int_msgs['tit_build_hex'], int_msgs['tit_enter_hex']])

            with st.spinner(int_msgs['tit_loading']):
                with build_hex:
                    get_sign()

                with hex_id:

                    st.session_state.manual_sign_id = st.session_state.manual_sign_id
                    st.text_input('', placeholder=int_msgs['tit_enter_sigh_id'], key='manual_sign_id')

                    st.text_input('',value='0', placeholder=int_msgs['tit_enter_future_sigh_id'], key='manual_future_sign_id')

                    if st.button(int_msgs['tit_build_hex'], key='btn_build_hex_by_id'):

                        sign_id = st.session_state.manual_sign_id if st.session_state.manual_sign_id != '' else '0'
                        if sign_id.isnumeric():
                            num_sign_id = int(sign_id)
                        else:
                            num_sign_id = 0
                        future_sign_id = st.session_state.manual_future_sign_id if st.session_state.manual_future_sign_id != '' else '0'
                        if future_sign_id.isnumeric():
                            num_future_sign_id = int(future_sign_id)
                        else:
                            num_future_sign_id = 0
                        if ((num_future_sign_id >= 0) and (num_future_sign_id < 65) and
                            (num_sign_id > 0) and (num_sign_id < 65)):
                            create_sign_by_id(num_sign_id, num_future_sign_id)
                        else:
                            st.warning(int_msgs['warn_hex_out_of_range'])

                sign = None
                if 'sign' in st.session_state.sign:
                    sign = st.session_state.sign['sign']
                draw_sign(st.session_state.sign['lines'], sign)

                if 'future_sign' in st.session_state.sign:
                    future_sign = st.session_state.sign['future_sign']
                    future_lines = st.session_state.sign['future_lines']
                    st.markdown('<hr style="border: 2px solid green;">', unsafe_allow_html=True)
                    draw_sign(future_lines, future_sign)

                if st.session_state.sign['ready']:
                    if st.button(int_msgs['tit_get_answer']):
                        st.switch_page('boc/boc_analysis.py')

            donate()