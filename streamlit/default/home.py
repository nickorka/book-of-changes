import streamlit as st

if __name__ == '__main__':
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
            st.markdown(int_msgs['page_home_part_1'], unsafe_allow_html=True)

            with st.container(horizontal_alignment='center'):
                if st.button(int_msgs['tit_begin']):
                    st.switch_page('boc/boc_ask_question.py')