import base64
import streamlit as st

def donate():
    int_msgs = st.session_state.interface_msgs
    st.markdown(int_msgs['page_donate_part_1'], unsafe_allow_html=True)

    cols = st.columns([0.4, 0.2, 0.4], vertical_alignment='center', border=False)
    with cols[0]:
        _, qr_col = st.columns([2, 1])
        qr_col.image('./assets/donation_paypal.png')

    cols[1].markdown(f'<center>{int_msgs["tit_donation_click"]}</center>', unsafe_allow_html=True)

    with cols[2]:
        # st.markdown(
        #     """<a href="https://410d28f6-debe-4b84-9ce5-9d7a09a98051.paylinks.godaddy.com/89ddb715-e981-4de9-a4e7-c4f">
        #     <img src="data:image/png;base64,{}" width="300">
        #     </a>""".format(
        #         base64.b64encode(open("./assets/donation.png", "rb").read()).decode()
        #     ),
        #     unsafe_allow_html=True
        # )

        st.markdown(
            """<a href="https://www.paypal.com/donate/?hosted_button_id=UUX9RDF6KEW3J">
            <img src="data:image/png;base64,{}" width="100">
            </a>""".format(
                base64.b64encode(open("./assets/donation.png", "rb").read()).decode()
            ),
            unsafe_allow_html=True
        )

