import streamlit as st
from boc_helper import donate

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
            st.markdown(int_msgs['page_about_part_1'], unsafe_allow_html=True)
            donate()
                # st.markdown('Or donate by the [![link](./assets/donation.png)](https://410d28f6-debe-4b84-9ce5-9d7a09a98051.paylinks.godaddy.com/89ddb715-e981-4de9-a4e7-c4f)')