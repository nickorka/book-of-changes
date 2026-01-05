import streamlit as st

if __name__ == '__main__':
    if st.button('Logout'):
        st.session_state.login = False
        st.success('Logged out successfully')
        st.rerun(scope="app")