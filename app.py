from fastapi import background
import streamlit as st
import os
from dotenv import load_dotenv
from langchain_pinecone import PineconeVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain.chains import create_history_aware_retriever
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain

# Import helpers and auth
from system_template import SYSTEM_TEMPLATE
from auth import AuthManager

import base64, os

def get_base64_of_file(file_path):
    """Convert image file to base64 so it can be used in CSS."""
    with open(file_path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode()
# ---------- Load Environment Variables ----------
load_dotenv()

# ---------- Custom UI Styles ---------- 
image_path = os.path.join("images", "main_bg.jpeg")
encoded_image = get_base64_of_file(image_path)


user_icon_path = "images/User_icon.png"
bot_icon_path = "images/Bot_icon.jpeg"

st.markdown("""
    <style>
            @import url('https://fonts.googleapis.com/css2?family=Alan+Sans:wght@300..900&display=swap');
            html,body{
            overflow: hidden;
            }
           html * {
            font-family: 'Alan Sans', sans-serif;
            }

    /* Page width */
    .block-container {
        max-width: 1100px;
        padding-top: 1rem;
            
    }
    section[data-testid="stAppScrollToBottomContainer"] {
            background-image:url("data:image/jpeg;base64,{encoded_image}");
            background-size: cover;

    }
            div[data-testid="stImageContainer"] {
        margin-left: 40px;   
    }

    div[data-testid="stMarkdownContainer"]>p>strong {
        font-size: x-large;
            font-weight: 800;
    }
    
   
    section[data-testid="stMain"] {
            background-color:#f3f3f3;

            }
    /* Input box */
    div[data-testid="stChatInput"] textarea {
        background-color: #ffffff;
        border-radius: 8px;
        border: 1px solid #dcdcdc;
    }

    div[data-testid="stToolbar"],div[data-testid="stBottomBlockContainer"]{
        background-color: #65493bcf;
        box-shadow: inset 0px -1px 0px 2px black;
            }
          
    div[data-testid="stForm"]{
            box-shadow: inset 0px -1px 0px 2px black;
    background-color: #65493bcf;
            }
            div[data-testid="stBottomBlockContainer"]{
            padding-bottom: 20px;
            padding-top: 20px;
            

            }
            div[data-testid="stForm"] label,div[data-testid="stForm"] h3{
            color: white;
            font-weight: bold;
            }
    /* Sidebar style */
    section[data-testid="stSidebar"] {
        background-color: #f3f3f3;
    }
            
    
            }
    </style>
""", unsafe_allow_html=True)


# ---------- New RAG Chain (cached) ----------
@st.cache_resource(show_spinner="🔄 Loading your Legal Assistant...")
def load_rag_chain_cached():
    """
    Loads all the necessary components for the RAG chain.
    This is cached to avoid reloading models and connections.
    """
    # Do NOT call load_dotenv() here — only once at top of app.py
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0.3, streaming=False)

    INDEX_NAME = "legal-doc-index"  # Your Pinecone index name
    vectorstore = PineconeVectorStore.from_existing_index(
        index_name=INDEX_NAME,
        embedding=embeddings
    )
    retriever = vectorstore.as_retriever(k=5)

    rephrase_prompt = ChatPromptTemplate.from_messages([
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
        ("user", "Given the above conversation, generate a concise, standalone search query...")
    ])
    history_aware_retriever = create_history_aware_retriever(
        llm, retriever, rephrase_prompt
    )

    final_prompt = ChatPromptTemplate.from_messages([
         ("system", SYSTEM_TEMPLATE + "\n\nUse the following context to answer:\n\n{context}"),
        MessagesPlaceholder(variable_name="chat_history"),
        ("user", "{input}"),
    ])
    question_answer_chain = create_stuff_documents_chain(llm, final_prompt)

    rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)
    return rag_chain


# --- CHANGED: This function now connects to the SQLite database ---
def get_session_history(session_id: str):
    """
    Creates and returns an SQLChatMessageHistory object for a given session ID.
    """
    connection_string = "sqlite:///users.db"
    return SQLChatMessageHistory(session_id=session_id, connection_string=connection_string)

# ---------- Initialize Auth Manager ----------
auth_manager = AuthManager()

# ---------- Authentication Check ----------
def check_authentication():
    """Check if user is authenticated"""
    return "user_id" in st.session_state and st.session_state.user_id is not None


def show_auth_pages():
    """Show login/signup pages with background image on the left and form on the right"""
    st.set_page_config(
        page_title="LegalBot - Authentication",
        page_icon="⚖️",
        layout="wide"
    )

    image_path = os.path.join("images", "login_bg.jpeg")
    encoded_image = get_base64_of_file(image_path)

    left, right = st.columns([2, 2])

   
    with left:
        st.markdown(
            f"""
            <style>
            .auth-container {{
                position: relative;
                height: 100vh;
                overflow: hidden;
            }}
            .auth-background {{
                background-image: url("data:image/jpeg;base64,{encoded_image}");
                background-size: cover;
                background-position: center;
                height: 100%;
                width: 100%;
                filter: blur(2px); /* Adjust blur value as needed */
            }}
            .auth-overlay {{
                position: absolute;
                top: 20px;
                left: 0;
                height: 100%;
                width: 100%;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: flex-start;
                background-color: rgba(0, 0, 0, 0.4); /* Dark overlay for better text visibility */
                color: white;
            }}
            .auth-overlay h1 {{
                font-size: 50px;
                font-weight: bold;
                text-shadow: -3px -3px 4px #000000; /* Adds a shadow for better highlight */
                margin-top: 140px;
                text-align: center;
            }}
            .auth-overlay h6 {{
                font-size: 30px;
                font-weight:normal;
                text-shadow: -3px -3px 4px #000000;
                margin-left: 10px;
                text-align: center;
            }}
            </style>
            <div class="auth-container">
                <div class="auth-background"></div>
                <div class="auth-overlay">
                    <h1>LegalBot</h1>
                    <h6> AI Based Legal Reference and Case Retrieval System</h6>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with right:
        
        st.markdown(
            f"""
            <style>
            .st-ae>div>div {{
            margin-top: 2rem;
              justify-content: space-between;
                     margin-bottom: 1rem;
            }}
            div[data-testid="stMarkdownContainer"]>p {{
             font-size: 1.1rem;
             font-weight: 600;
            }}
            </style>
            
            """,
            unsafe_allow_html=True
        )
        tab1, tab2 = st.tabs(["Login", "Sign Up"])

        with tab1:
            user_data = auth_manager.login()
            if user_data:
                user_id, first_name, last_name = user_data
                st.session_state.user_id = user_id
                st.session_state.user_name = f"{first_name} {last_name}"
                st.rerun()

        with tab2:
            if auth_manager.signup():
                st.info("Account created successfully! Please switch to the Login tab to sign in.")

import base64, os


def show_legalbot_interface():
    """Show the main LegalBot interface"""
    st.set_page_config(
        page_title="LegalBot - AI Legal Reference and Case Retrieval System",
        page_icon="⚖️",
        layout="wide"
    )

    # --- NEW: Background image for chat interface ---
    image_path = os.path.join("images", "main_bg.jpeg")  # change to your file
    encoded_image = get_base64_of_file(image_path)

    st.markdown(
        f"""
        <style>
        /* --- Background for whole app --- */
        .stApp {{
            background-image: url("data:image/jpeg;base64,{encoded_image}");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
        }}
        [data-testid="stChatMessageAvatar"] img {{
    border-radius: 50%;
    width: 40px;
    height: 40px;
}}

        /* --- Chat bubbles semi-transparent --- */
        .stChatMessage div[data-testid="stMarkdownContainer"] {{
            background-color:rgb(130 107 96 / 45%);;
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 8px;
            color: white;
            border: 1px solid #dcdcdc;
        }}
        .stChatMessage div[data-testid="stMarkdownContainer"]:hover {{
            background-color: rgb(130 107 96 / 85%);
        }}
        
        div[data-testid="stSidebarContent"] {{
            background-color: #EDE0E4;
    }}

       .st-emotion-cache-1fee4w7 {{
           background-color: transparent;
       }}

        /* --- Chat input box semi-transparent --- */
        div[data-testid="stChatInput"] textarea {{
            
            border-radius: 8px;
            border: 1px solid #dcdcdc;
        }}

        div[data-testid="stHeadingWithActionElements"]>h2{{
        font-size:16px;
        
        }}
        .e1hznt4w0 * {{
            font-weight: 600;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

    # ---  header ---
    st.markdown("""
<div style="
    background-color: rgba(255, 255, 255, 0.15); 
    backdrop-filter: blur(10px);
    border-radius: 16px; 
    padding: 24px; 
    margin: 20px auto; 
    max-width: 900px;
    color: white;
    text-align: center;
    border: 1px solid rgba(255, 255, 255, 0.3);
    box-shadow: 0 8px 20px rgba(0,0,0,0.3);
">
    <h2 style='margin-bottom: 8px;'>Your AI-powered legal assistant</h2>
    <p style='font-size: 1rem; color: #f0f0f0;'>
        Ask questions about Indian law and get context-aware answers instantly.
    </p>
</div>
""", unsafe_allow_html=True)
    st.divider()

    # Sidebar - always visible
    with st.sidebar:
      
        show_user_profile_sidebar()

       

def show_user_profile_sidebar():
    """Show user profile in sidebar"""
    user_id = st.session_state.get("user_id")
    if not user_id:
        return
    
    # Get user's profile picture or use default
    profile_pic = auth_manager.get_user_profile_picture(user_id)
    
    # Welcome message
    if "user_name" in st.session_state:
        st.markdown(f"**Welcome, {st.session_state.user_name}!**")
    
    st.markdown("---")
    
    # Profile picture
    if profile_pic:
        st.image(profile_pic, width=150)
    else:
        # Default profile icon with user's initial
        user_name = st.session_state.get("user_name", "User")
        initial = user_name[0].upper() if user_name else "U"
        
        # Create a circular profile icon using HTML/CSS
        st.markdown(f"""
        <div style="
            width: 150px; 
            height: 150px; 
            border-radius: 50%; 
            background-color: #FF6B6B; 
            display: flex; 
            align-items: center; 
            justify-content: center; 
            color: white; 
            font-weight: bold; 
            font-size: 48px;
            margin: 0 auto;
        ">{initial}</div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Action buttons
    if st.button("👤 View Profile", key="sidebar_profile_btn", use_container_width=True):
        st.session_state.show_profile = True
        
    
    if st.button("🚪 Logout", key="sidebar_logout_btn", type="secondary", use_container_width=True):
        auth_manager.logout()
    
    st.markdown("---")
    
    
    
    st.markdown("### 🔧 Quick Actions")
    if st.button("📝 New Chat", key="new_chat_btn", use_container_width=True):
        # Clear current session messages
        if "messages" in st.session_state:
            st.session_state.messages = []
        
        # Clear database history for this session
        session_id = st.session_state.get("session_id", f"user_{st.session_state.user_id}_session")
        history = get_session_history(session_id)
        history.clear()
        
        st.rerun()

# ---------- Main App Logic ----------
if not check_authentication():
    show_auth_pages()
else:
    # Check if user wants to see profile page
    if st.session_state.get("show_profile", False):
        # Show profile page
        st.set_page_config(
            page_title="LegalBot - Profile",
            page_icon="⚖️",
            layout="wide"
        )
        
        # Header with back button
        col1, col2 = st.columns([1, 4])
        
        with col1:
            if st.button("← Back", type="secondary"):
                st.session_state.show_profile = False
                st.rerun()
        
        with col2:
            st.title("")
        
        st.divider()
        
        # Show profile page
        auth_manager.show_profile_page(st.session_state.user_id)
    else:
        # Show main LegalBot interface
        show_legalbot_interface()
        

        if "rag_chain" not in st.session_state:
            loading_placeholder = st.empty()
            with loading_placeholder.container():
                gif_path = os.path.join("images", "scales.gif")
                

                
                st.image(
                gif_path,
                caption="",
                width=200
                )

            st.session_state["rag_chain"] = load_rag_chain_cached()
            loading_placeholder.empty()
        rag_chain = st.session_state["rag_chain"]

        # Create the final conversational chain with persistent, SQL-backed memory
        conversational_rag_chain = RunnableWithMessageHistory(
            rag_chain,
            get_session_history,
            input_messages_key="input",
            history_messages_key="chat_history",
            output_messages_key="answer",
        )

        # --- NEW: Load history and display past messages ---
        # This pulls messages from the users.db file for the current session_id
        session_id = st.session_state.get("session_id", f"user_{st.session_state.user_id}_session")
        history = get_session_history(session_id)
        st.session_state.messages = history.messages

        for message in st.session_state.messages:
            role = "user" if message.type == "human" else "assistant"
            avatar = user_icon_path if role == "user" else bot_icon_path

            with st.chat_message(role, avatar=avatar):
                st.markdown(message.content)

        with st.chat_message("assistant", avatar=bot_icon_path):
            st.markdown("Hello! How can I assist you today?")
        # Handle new user input
        if prompt := st.chat_input("Ask a question about the Indian Penal Code..."):
            with st.chat_message("user", avatar=user_icon_path):

                st.markdown(prompt)

            config = {"configurable": {"session_id": session_id}}
            
            with st.chat_message("assistant", avatar=bot_icon_path):
                with st.spinner("🔍 Searching legal documents and generating response..."):
                    try:
                        # Get response from RAG chain
                        print(f"🔍 Processing query: {prompt}")
                        response = conversational_rag_chain.invoke({"input": prompt}, config=config)
                        print(f"📊 RAG response keys: {response.keys() if response else 'None'}")
                        
                        # Display the response
                        if "answer" in response:
                            print(f"✅ Generated answer: {response['answer'][:100]}...")
                            st.markdown(response["answer"])
                        else:
                            print(f"❌ No answer in response: {response}")
                            st.markdown("I apologize, but I couldn't generate a proper response. Please try rephrasing your question.")
                    except Exception as e:
                        print(f"❌ Error in RAG chain: {e}")
                        st.markdown(f"I encountered an error while processing your request: {str(e)}")
