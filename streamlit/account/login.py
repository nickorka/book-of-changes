import streamlit as st

def signup():
    st.session_state.password = ''

if __name__ == '__main__':
    st.title('Login')
    login_name = st.text_input('Email', key='login_name')
    password = st.text_input('Password', key='password')
    notes_placeholder = st.empty()
    cols = st.columns(2)
    with cols[0]:
        if st.button('Login'):
            notes_placeholder.success('Login Successfully')
            st.session_state.login = True
            st.rerun(scope='app')
    with cols[1]:
        if st.button('Sign Up', on_click=signup):
            if st.session_state.login_name:
                notes_placeholder.success('Sign Up Successfully. Login to continue')
            else:
                notes_placeholder.error('The email already registered. Try again.')