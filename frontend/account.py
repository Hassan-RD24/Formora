import streamlit as st


def show_delete_account(client):
    ar = st.session_state.get("lang") == "ar"
    say = lambda a, e: a if ar else e

    with st.expander(say("حذف الحساب", "Delete account")):
        st.warning(say("هيتمسح حسابك وكل بياناتك نهائيًا، ومفيش رجوع",
                       "Your account and all your data will be permanently deleted"))
        sure = st.checkbox(say("أنا متأكد", "I am sure"), key="delete_sure")
        if st.button(say("احذف حسابي", "Delete my account"), disabled=not sure):
            try:
                client.rpc("delete_my_account").execute()
            except Exception as e:
                print(e)
                st.error(say("تعذر حذف الحساب", "Could not delete the account"))
                return
            try:
                client.auth.sign_out()
            except Exception as e:
                print(e)  # الحساب اتمسح بالفعل
            for k in list(st.session_state.keys()):
                if k != "lang":
                    del st.session_state[k]
            st.rerun()