import streamlit as st
import json
from snowflake.snowpark import Session
import base64
from uuid import uuid4
from streamlit_cookies_controller import CookieController

@st.cache_resource
def get_sf_session():
    with open('./assets/sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    return Session.builder.configs(sf_connection).create()

@st.cache_data
def get_ru_counts():
    session = get_sf_session()
    interface_count = session.sql("SELECT COUNT(*) AS CNT FROM INTERFACE_TEXT WHERE LANG_CODE = 'ru'").collect()[0]['CNT']
    trigram_count = session.sql("SELECT COUNT(*) AS CNT FROM TRIGRAM_INFO WHERE LANG_CODE = 'ru'").collect()[0]['CNT']
    return interface_count, trigram_count

@st.cache_data(show_spinner='Loading...')
def init_interface():
    session = get_sf_session()

    if 'llm_model' not in st.session_state:
        # st.session_state['llm_model'] = 'mistral-large2'
        st.session_state['llm_model'] = session.sql('select NAME from AI_MODEL').collect()[0][0]

    # languages
    if 'languages' not in st.session_state:
        st.session_state['languages'] = session.sql('select CODE, NATIVE_NAME as NAME from LANGUAGES').to_pandas()

    if 'curr_lang' not in st.session_state:
        if 'curr_lang' in st.context.cookies:
            browser_lang = st.context.cookies['curr_lang']
        else:
            browser_lang = st.context.locale.split('-')[0]
        lang_df = st.session_state.languages
        if lang_df[lang_df['CODE'] == browser_lang].shape[0] == 0:
            st.session_state['curr_lang'] = 'ru'
            st.session_state['curr_lang_name'] = 'Russian'
        else:
            st.session_state['curr_lang'] = browser_lang
            st.session_state['curr_lang_name'] = lang_df[lang_df['CODE'] == browser_lang].iloc[0]['NAME']

    lang = st.session_state.curr_lang
    ru_interface_count, ru_trigram_count = get_ru_counts()

    if 'interface_msgs' not in st.session_state:
        df = session.sql(f"""
            SELECT CODE, LANG_TEXT
            FROM INTERFACE_TEXT
            WHERE LANG_CODE = '{lang}'
        """).to_pandas()
        if len(df) < ru_interface_count:
            session.sql(f"""
                INSERT INTO INTERFACE_TEXT (CODE, LANG_CODE, LANG_TEXT)
                SELECT ru.CODE, '{lang}',
                       SNOWFLAKE.CORTEX.TRANSLATE(ru.LANG_TEXT, 'ru', '{lang}')
                FROM INTERFACE_TEXT ru
                LEFT JOIN INTERFACE_TEXT existing
                    ON existing.CODE = ru.CODE AND existing.LANG_CODE = '{lang}'
                WHERE ru.LANG_CODE = 'ru'
                  AND existing.CODE IS NULL
            """).collect()
            df = session.sql(f"""
                SELECT CODE, LANG_TEXT
                FROM INTERFACE_TEXT
                WHERE LANG_CODE = '{lang}'
            """).to_pandas()
        st.session_state['interface_msgs'] = dict(zip(df['CODE'], df['LANG_TEXT']))

    if 'trigrams' not in st.session_state:
        df = session.sql(f"""
            SELECT BINARY_SIGN, SIGN_NAME AS LANG_TEXT
            FROM TRIGRAM_INFO
            WHERE LANG_CODE = '{lang}'
        """).to_pandas()
        if len(df) < ru_trigram_count:
            session.sql(f"""
                INSERT INTO TRIGRAM_INFO (BINARY_SIGN, LANG_CODE, SIGN_NAME)
                SELECT ru.BINARY_SIGN, '{lang}',
                       SNOWFLAKE.CORTEX.TRANSLATE(ru.SIGN_NAME, 'ru', '{lang}')
                FROM TRIGRAM_INFO ru
                LEFT JOIN TRIGRAM_INFO existing
                    ON existing.BINARY_SIGN = ru.BINARY_SIGN AND existing.LANG_CODE = '{lang}'
                WHERE ru.LANG_CODE = 'ru'
                  AND existing.BINARY_SIGN IS NULL
            """).collect()
            df = session.sql(f"""
                SELECT BINARY_SIGN, SIGN_NAME AS LANG_TEXT
                FROM TRIGRAM_INFO
                WHERE LANG_CODE = '{lang}'
            """).to_pandas()
        st.session_state['trigrams'] = dict(zip(df['BINARY_SIGN'], df['LANG_TEXT']))




def init():

    if 'debug' not in st.session_state:
        st.session_state['debug'] = False

    if "user_uuid" not in st.session_state:
        # Check if a UUID already exists in the cookies
        if 'user_uuid' in st.context.cookies:
            # Use the existing UUID
            st.session_state["user_uuid"] = st.context.cookies["user_uuid"]
        else:
            # Initialize the cookie controller
            controller = CookieController()
            # If no UUID found, generate a new one and set the cookie
            new_uuid = str(uuid4())
            controller.set("user_uuid", new_uuid) # Set the cookie
            st.session_state["user_uuid"] = new_uuid

    if 'user_id' not in st.session_state:
        st.session_state['user_id'] = 'unknown'

    if 'analysis' not in st.session_state:
        st.session_state['analysis'] = False

    if 'sign' not in st.session_state:
        st.session_state['sign'] = {
            'ready': False
        }

    if 'sign_id' not in st.session_state:
        st.session_state.sign_id = None

    if 'manual_sign_id' not in st.session_state:
        st.session_state.manual_sign_id = None

    if 'result_ready' not in st.session_state:
        st.session_state['result_ready'] = False

    if 'login' not in st.session_state:
        st.session_state['login'] = False

    if 'question' not in st.session_state:
        st.session_state['question'] = None

def chang_language():
    # Initialize the cookie controller
    controller = CookieController()
    st.session_state['curr_lang'] = st.session_state.languages[st.session_state.languages['NAME'] == st.session_state.curr_lang_name].iloc[0]['CODE']
    controller.set('curr_lang', st.session_state.curr_lang)
    del st.session_state['interface_msgs']
    del st.session_state['trigrams']
    if 'hexagrams' in st.session_state:
        del st.session_state['hexagrams']
    init_interface.clear()

@st.cache_data
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

def set_png_as_page_bg(png_file):
    bin_str = get_base64_of_bin_file(png_file)
    page_bg_img = f"""
    <style>
    [data-testid="stAppViewContainer"] {{
    background-image: url("data:image/jpg;base64,{bin_str}");
    background-size: cover;
    background-position: center center;
    background-repeat: no-repeat;
    background-attachment: fixed
    }}
    
    [data-testid="stAppViewContainer"] > .main {{
    background-color: rgba(255, 255, 255, 0.5); /* White background for main content (opacity 1) */
    padding: 20px; /* Optional: add some padding so content isn't touching edges */
    }}

    [data-testid="stHeader"] {{
    background-color: rgba(0,0,0,0);
    background: rgba(0,0,0,0)
    }}

    /* Target the header container which holds the top navigation */
/*    div[data-testid="stHeader"] {{
        background-color: #061E42; /* Replace with your desired color (e.g., RoyalBlue) */
        background-image: none; /* Ensure no default gradient interferes */
        color: white; /* Change text color for readability */
    }}
    /* You might also need to target the navigation links themselves if the text color doesn't change automatically */
    div[data-testid="stHeader"] .stPageLink-NavLink {{
    color: white;
    }}
    div[data-testid="stHeader"] .stPageLink-NavLink-Active {{
    color: #496C9F; /* Color for the active (selected) page link */
    }}
 */   
    [data-testid="stSidebar"] {{
    background-color: rgba(255, 255, 255, 0.8); /* Optional: style the sidebar */
    }}
    
    </style>
    """
    st.markdown(page_bg_img, unsafe_allow_html=True)

if __name__ == '__main__':
    st.logo('assets/donation.png', icon_image='assets/donation.png')
    st.set_page_config(page_title='Book of Changes') #, layout='wide')
    set_png_as_page_bg('assets/back1.jpg')

    init_interface()

    if 'interface_msgs' not in st.session_state:
        init_interface.clear()
        init_interface()

    int_msgs = st.session_state.interface_msgs

    st.set_page_config(page_title=int_msgs['tit_boc'])

    init()

    _, top_right = st.columns([3, 1])
    # with st.sidebar:
    #     st.checkbox('Debug:', key='debug')
    with top_right:
        st.selectbox(
            # int_msgs['language'],
            '',
            st.session_state.languages['NAME'],
            key='curr_lang_name',
            index=int(st.session_state.languages[st.session_state.languages['CODE'] == st.session_state.curr_lang].index[0]),
            on_change=chang_language
        )

    home_page = st.Page('default/home.py', title=int_msgs['tit_main'], icon=':material/home:', default=True)
    about_page = st.Page('default/about.py', title=int_msgs['tit_about'], icon=':material/psychology_alt:')
    policy_page = st.Page('default/policy.py', title=int_msgs['tit_policy'], icon=':material/policy:')


    boc_signs_page = st.Page('boc/boc_signs.py', title=int_msgs['tit_signs'], icon=':material/book:')
    boc_ask_question_page = st.Page('boc/boc_ask_question.py', title=int_msgs['tit_ask_question'], icon=':material/question_exchange:')
    boc_analysis_page = st.Page('boc/boc_analysis.py', title=int_msgs['tit_analysis'], icon=':material/book:')

    settings_page = st.Page('account/settings.py', title=int_msgs['tit_settings'], icon=':material/settings:')
    login_page = st.Page('account/login.py', title='Login', icon=':material/login:')
    logout_page = st.Page('account/logout.py', title='Logout', icon=':material/logout:')

    # pages_dict = {
    #     int_msgs['tit_main']: home_page,
    #     # int_msgs['tit_boc']: {'Signs': boc_signs_page},
    #     int_msgs['tit_about']: about_page,
    #     # 'Account': [settings_page]
    # }

    pages_dict = {
        '': [home_page, about_page, policy_page],
        int_msgs['tit_boc']: [
            boc_ask_question_page,
                boc_analysis_page
            ]
    }

    pg = st.navigation(
        pages_dict,
        position='sidebar',
        expanded=True
    )
    pg.run()

    if st.session_state.debug:
        with st.sidebar:
            st.write(st.session_state)
