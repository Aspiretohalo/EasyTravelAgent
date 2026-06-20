import json
import logging
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.services.llm_factory import create_light_llm

logger = logging.getLogger("easytravel.profiling")


async def profiling_node(state: AgentState) -> AgentState:
    logger.info(f"分析用户偏好: dest={state.get('destination')}, tags={state.get('tags')}")
    llm = create_light_llm()

    system = SystemMessage(content="""你是用户需求分析师。你的唯一职责是从用户输入中提取信息。
严禁进行任何规划、建议或推理。只输出JSON格式的数据。

输出格式：
{
  "destination": "目的地名称",
  "days": 天数,
  "tags": ["标签1", "标签2"],
  "avoid": ["避讳1"],
  "preferences": {"pace": "轻松/适中/紧凑", "focus": "自然/人文/美食/购物/亲子"}
}""")

    human = HumanMessage(content=(
        f"目的地: {state.get('destination')}\n"
        f"天数: {state.get('days')}\n"
        f"偏好标签: {state.get('tags')}\n"
        f"避讳: {state.get('avoid')}\n"
        + (f"用户附加描述: {state.get('free_text')}" if state.get('free_text') else "")
    ))

    try:
        response = await llm.ainvoke([system, human])
        content = response.content.strip()

        # Extract JSON from markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        profile = json.loads(content)
        state["user_profile"] = profile
        state["status"] = "retrieving"
        logger.info(f"偏好提取成功: pace={profile.get('preferences',{}).get('pace')}, focus={profile.get('preferences',{}).get('focus')}")
    except Exception as e:
        logger.warning(f"偏好提取失败, 使用默认值: {e}")
        state["user_profile"] = {
            "destination": state.get("destination"),
            "days": state.get("days"),
            "tags": state.get("tags", []),
            "avoid": state.get("avoid", []),
            "preferences": {"pace": "适中", "focus": "综合"},
        }
        state["status"] = "retrieving"

    return state
