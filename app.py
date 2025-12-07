import streamlit as st
import dashscope
from dashscope import Generation
from http import HTTPStatus
import json
import re

# ==========================================
# 1. 核心配置
# ==========================================
st.set_page_config(
    page_title="走柳 | 剧本杀心测", 
    page_icon="🎋", 
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ==========================================
# 2. 🔑 API Key 设置
# ==========================================
# 👇👇👇 请在这里填入你的阿里云 API Key 👇👇👇
MY_API_KEY = "sk-93ad1e42cbe64e1fa209a50ea40636ee" 

if "sk-" not in MY_API_KEY:
    st.error("⚠️ 还没填 Key！请在代码第 20 行填入你的阿里云 API Key。")
    st.stop()

dashscope.api_key = MY_API_KEY
MODEL_NAME = "qwen3-max"

# ==========================================
# 3. 界面设计 (极简·去除关系网区块)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #FAFAFA; color: #444; font-family: "Source Serif Pro", "SimSun", serif; }
    .main-title { font-size: 2.2rem; font-weight: 600; text-align: center; color: #2b2b2b; margin-top: 10px; font-family: "SimSun", serif; letter-spacing: 3px; }
    .sub-title { font-size: 0.9rem; text-align: center; color: #999; margin-bottom: 30px; letter-spacing: 3px; font-weight: 300; }
    
    .stTextInput input, .stTextArea textarea {
        background-color: #FFFFFF !important; color: #333 !important;
        border: 1px solid #E0E0E0 !important; border-radius: 8px !important; padding: 10px 15px !important;
    }
    
    .stButton > button {
        background-color: #FFFFFF !important; color: #444 !important;
        border: 1px solid #E0E0E0 !important; border-radius: 8px !important;
        width: 100% !important; padding: 0.6rem 1rem !important;
        font-family: "SimSun", serif !important; font-size: 1rem !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02) !important;
    }
    
    /* 玩家标签 */
    .badge-player { background-color: #E8F5E9; color: #2E7D32; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: bold; border: 1px solid #C8E6C9; }
    
    #MainMenu, footer, header {visibility: hidden;}
    [data-testid="stForm"] { border: none; padding: 0; }
    p, h1, h2, h3, li, div, label, span { color: #444444 !important; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 4. JSON 清洗与 AI 调用
# ==========================================
def clean_parse_json(text):
    try: return json.loads(text)
    except: pass
    try:
        match = re.search(r'(\{.*\}|\[.*\])', text.strip(), re.DOTALL)
        if match: return json.loads(match.group(0))
    except: return None
    return None

def call_ai_service(prompt, system_prompt, enable_search=False, temperature=0.1):
    messages = [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': prompt}]
    try:
        response = Generation.call(
            model=MODEL_NAME,
            messages=messages,
            result_format='message',
            enable_search=enable_search,
            temperature=temperature,
            max_tokens=2500
        )
        if response.status_code == HTTPStatus.OK:
            return clean_parse_json(response.output.choices[0]['message']['content'])
        else:
            st.error(f"Error: {response.code} - {response.message}")
            return None
    except Exception as e:
        st.error(f"Exception: {e}")
        return None

# ==========================================
# 5. 业务逻辑 (去繁就简)
# ==========================================

def get_script_info(script_name):
    """步骤1：查询信息 (剔除宏观关系网，专注角色单体)"""
    
    prompt = f"""
    请全网搜索剧本杀《{script_name}》的详细资料。
    
    【任务目标】：精准提取 故事背景 和 玩家角色详情。
    
    【核心要求】：
    1. **删除关系网板块**：不需要总结复杂的人物关系网，只需在角色里注明 CP 即可。
    2. **角色纯净度**：只列出玩家角色，严禁包含 NPC/DM。
    3. **信息准确性**：
       - **性格**：详细描述（如：隐忍、疯批、恋爱脑）。
       - **CP/羁绊**：只写官方明面上的绑定（如：XX的情侣、XX的哥哥）。如果没有，填“无”。
       - **雷点**：非常重要，必须精准（如：坐牢位、抗压位）。
    
    请严格以 JSON 格式返回：
    {{
        "title": "剧本名", "studio": "工作室", "publish_date": "时间",
        "story": "官方背景故事简介...",
        "characters": [
            {{
                "name": "角色名",
                "role_type": "玩家",
                "gender": "性别",
                "desc": "详细性格与人设描述",
                "eat_line": "吃线类型",
                "thunder": "雷点",
                "cp": "羁绊对象 (格式：名字-关系，如：张三-情侣)"
            }}
        ]
    }}
    """
    return call_ai_service(prompt, "你是一个极简主义的数据整理专家。只输出纯JSON。", enable_search=True, temperature=0.1)

def fix_characters_by_text(current_data, user_text):
    """补全功能"""
    prompt = f"""
    根据用户文本修正剧本《{current_data.get('title')}》信息。
    用户文本：{user_text}
    要求：提取故事、角色、性格、CP、雷点。只保留玩家角色。
    返回 JSON (结构同上)。
    """
    return call_ai_service(prompt, "数据清洗专家。只输出纯JSON。", enable_search=False)

def generate_heart_test(script_info):
    """步骤2：生成题目"""
    player_chars = [c for c in script_info['characters'] if c.get('role_type') == '玩家']
    
    prompt = f"""
    剧本：《{script_info.get('title')}》
    玩家角色：{json.dumps(player_chars, ensure_ascii=False)}
    
    任务：全网搜索攻略，结合角色【性格】和【雷点】，生成 15 道心测题。
    目的：帮玩家避雷，找到最适合的角色。
    
    请严格以 JSON 返回题目列表。
    """
    return call_ai_service(prompt, "只输出纯JSON。", enable_search=True, temperature=0.5)

def analyze_result(script_info, user_answers):
    """步骤3：分析结果"""
    player_chars = [c for c in script_info['characters'] if c.get('role_type') == '玩家']
    prompt = f"""
    玩家池：{json.dumps(player_chars, ensure_ascii=False)}
    用户回答：{user_answers}
    逻辑：匹配性格最像、且不踩雷点的角色。
    以 JSON 返回：{{ "best_match": "", "best_reason": "", "second_match": "", "second_reason": "" }}
    """
    return call_ai_service(prompt, "只输出纯JSON文本。", enable_search=False)

# ==========================================
# 6. 页面流程
# ==========================================

if 'step' not in st.session_state: st.session_state.step = 'search'
if 'script_data' not in st.session_state: st.session_state.script_data = None
if 'questions' not in st.session_state: st.session_state.questions = []
if 'show_fix_box' not in st.session_state: st.session_state.show_fix_box = False

st.markdown('<div class="main-title">走 柳</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">唯一剧本杀动态心测</div>', unsafe_allow_html=True)

# --- 搜索页 ---
if st.session_state.step == 'search':
    st.markdown("<br>", unsafe_allow_html=True)
    with st.form("search_form"):
        query = st.text_input(" ", placeholder="输入剧本名 (如: 告别诗)...", label_visibility="collapsed")
        st.caption("🔍 逻辑：**全网搜索** + **纯净玩家模式**")
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        if st.form_submit_button("查 询", use_container_width=True):
            if query:
                with st.spinner("Qwen-Max 正在检索..."):
                    data = get_script_info(query)
                    if data:
                        st.session_state.script_data = data
                        st.session_state.step = 'info'
                        st.rerun()
            else:
                st.warning("请输入剧本名字")

# --- 信息页 ---
elif st.session_state.step == 'info':
    data = st.session_state.script_data
    if st.button("← 搜别的本", use_container_width=True):
        st.session_state.step = 'search'
        st.rerun()

    st.markdown(f"### {data.get('title', '剧本')}")
    st.caption(f"🏢 {data.get('studio', '未知')} | 📅 {data.get('publish_date', '未知')}")
    
    # 1. 故事简介
    st.markdown("#### 📖 故事背景")
    st.info(data.get('story', '暂无简介'))
    
    # 2. 角色列表 (去掉了乱七八糟的关系图)
    col_l, col_r = st.columns([3, 1])
    with col_l: st.markdown("#### 🎭 玩家角色")
    with col_r: 
        if st.button("📝 补全"): st.session_state.show_fix_box = not st.session_state.show_fix_box

    if st.session_state.show_fix_box:
        user_text = st.text_area("粘贴文本修正数据...", height=150)
        if st.button("🚀 提交修正", use_container_width=True):
            if user_text:
                with st.spinner("重构中..."):
                    new_data = fix_characters_by_text(data, user_text)
                    if new_data:
                        st.session_state.script_data = new_data
                        st.session_state.show_fix_box = False
                        st.success("更新成功！")
                        st.rerun()

    has_player = False
    for char in data.get('characters', []):
        if char.get('role_type', '玩家') != '玩家': continue
        has_player = True
        
        # 优化卡片标题
        gender_icon = "♂️" if char.get('gender') == '男' else "♀️"
        
        with st.expander(f"{char['name']} {gender_icon}"):
            st.markdown('<span class="badge-player">🟢 玩家位</span>', unsafe_allow_html=True)
            
            # 性格与人设
            st.markdown(f"**🧠 性格**：\n{char.get('desc', '暂无介绍')}")
            
            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                # 这里只显示简单的羁绊，不画图
                st.markdown(f"**🔗 羁绊**：\n{char.get('cp', '无')}")
            with col2:
                st.markdown(f"**⚡ 雷点**：\n{char.get('thunder', '无')}")
                
            st.caption(f"🥘 吃线：{char.get('eat_line', '未知')}")
    
    if not has_player: st.warning("⚠️ 未找到玩家角色，请手动补全。")

    st.divider()
    if st.button("开始心测 (精准匹配)", use_container_width=True):
        with st.spinner("正在生成测题..."):
            qs = generate_heart_test(data)
            if qs:
                st.session_state.questions = qs
                st.session_state.step = 'test'
                st.rerun()

# --- 做题页 ---
elif st.session_state.step == 'test':
    st.progress(0.5, text="请依直觉作答...")
    questions = st.session_state.questions
    with st.form("quiz"):
        for i, q in enumerate(questions):
            st.markdown(f"**{i+1}. {q['question']}**")
            st.radio(" ", q['options'], key=f"q_{i}", label_visibility="collapsed")
            st.divider()
        if st.form_submit_button("查看结果", use_container_width=True):
            answers = [f"Q{i}: {st.session_state.get(f'q_{i}')}" for i in range(15)]
            st.session_state.final_answers = answers
            st.session_state.step = 'result'
            st.rerun()

# --- 结果页 ---
elif st.session_state.step == 'result':
    st.balloons()
    st.markdown("### 🎋 分析报告")
    with st.spinner("逻辑匹配中..."):
        if 'res' not in st.session_state:
            res = analyze_result(st.session_state.script_data, st.session_state.final_answers)
            st.session_state.res = res
        else: res = st.session_state.res
            
    if res:
        st.success(f"🏆 首选：{res.get('best_match')}")
        st.write(res.get('best_reason'))
        st.info(f"🥈 次选：{res.get('second_match')}")
        st.write(res.get('second_reason'))
    
    if st.button("再测一次", use_container_width=True):
        st.session_state.clear()
        st.rerun()
