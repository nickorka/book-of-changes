import streamlit as st
from snowflake.snowpark import Session
import json
from boc_helper import donate

def main():
    question = None
    if 'question' in st.session_state:
        question = st.session_state.question
        st.session_state['question'] = st.session_state.question
    if 'sign' in st.session_state:
        st.session_state['sign'] = st.session_state.sign
    future_sign_id = 0
    if 'future_sign' in st.session_state.sign:
        future_sign_id = st.session_state.sign['future_sign']['SIGN']
    if 'curr_lang' in st.session_state:
        st.session_state['curr_lang'] = st.session_state.curr_lang

    if (question is not None) and st.session_state['sign']['ready']:
        donate()
        sign_id = st.session_state.sign['sign']['SIGN']
        if not st.session_state.result_ready:

            st.write(f'{sign_id} -> {future_sign_id}')
            session = get_sf_session()
            try:
                st.session_state['answer'] = session.sql(f"""call get_boc_answer(
                    '{st.session_state.curr_lang}',
                    '{st.session_state.question}',
                    {sign_id},
                    {future_sign_id},
                    '{st.session_state.llm_model}',
                    '{st.session_state.user_uuid}',
                    '{st.session_state.user_id}'
                )
                """).collect()[0]['GET_BOC_ANSWER']

                st.session_state.result_ready = True
            except Exception as e:
                st.write(f'There is some error:\n{e}')
            finally:
                session.close()


    else:
        st.markdown(f':warning: **{int_msgs["warn_boc_sign_first"]}**', unsafe_allow_html=True)
        if st.button(int_msgs['tit_ask_question']):
            st.switch_page('boc/boc_ask_question.py')
        st.stop()

    if st.session_state.debug:
        st.markdown(st.session_state.answer[0], unsafe_allow_html=True)
    # st.markdown(st.session_state.answer[1]['choices'][0]['messages'].replace('markdown', ''), unsafe_allow_html=True)
    st.markdown(st.session_state.answer.replace('markdown', '').replace('```', ''), unsafe_allow_html=True)
    st.markdown(int_msgs['warn_disclamer'], unsafe_allow_html=True)


def get_sf_session():
    with open('./assets/sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    session = Session.builder.configs(sf_connection).create()
    return session


if __name__ == "__main__":

    if st.session_state.debug:
        st.sidebar.write(st.session_state)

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

            # st.session_state.result_ready = st.checkbox('Result is ready', st.session_state.result_ready)
            with st.spinner(int_msgs['boc_wait_answer']):
                main()