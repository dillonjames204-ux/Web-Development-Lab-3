# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests
import streamlit as st
from pydantic_ai import Agent
import os
# Use the Gemini API key stored in Streamlit secrets.
os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]

MODEL = "google:gemini-3.5-flash-lite"

# Your tools go here (You must define your tools before your agent!):
def get_opponent_record(matchup: dict) -> dict:
    """Count Georgia Tech's wins, losses, and ties against an opponent."""
    games = matchup["games"]
    wins = 0
    losses = 0
    ties = 0
    for game in games:
        if game["homeTeam"] == "Georgia Tech":
            tech_score = game["homeScore"]
            opponent_score = game["awayScore"]
        else:
            tech_score = game["awayScore"]
            opponent_score = game["homeScore"]
        if tech_score is None or opponent_score is None:
            continue
        if tech_score > opponent_score:
            wins += 1
        elif tech_score < opponent_score:
            losses += 1
        else:
            ties += 1
    return {"wins": wins, "losses": losses, "ties": ties}


def get_player_record(player_data: list, player_name: str) -> list:
    """Find all statistics for one Georgia Tech player."""
    player_stats = []
    for stat in player_data:
        if stat["player"].lower() == player_name.lower():
            player_stats.append(stat)
    return player_stats


# AI helped write this function to retrieve player stats from CFBD.
def get_player_stats(year: int, category: str) -> list:
    """Get Georgia Tech player statistics from CFBD."""
    response = requests.get(
        "https://api.collegefootballdata.com/stats/player/season",
        params={"year": year, "team": "Georgia Tech", "category": category},
        headers={"Authorization": f"Bearer {st.secrets['CFBD_API_KEY']}"},
    )
    response.raise_for_status()
    return response.json()


# AI helped write this function to retrieve opponent history from CFBD.
def get_matchup(opponent: str, start_year: int) -> dict:
    """Get Georgia Tech's game history against an opponent."""
    response = requests.get(
        "https://api.collegefootballdata.com/teams/matchup",
        params={
            "team1": "Georgia Tech",
            "team2": opponent,
            "minYear": start_year
        },
        headers={"Authorization": f"Bearer {st.secrets['CFBD_API_KEY']}"},
    )
    response.raise_for_status()
    return response.json()

# AI helped write this tool so the chatbot can look up player statistics.
def player_stats_tool(year: int, category: str, player_name: str) -> list:
    """Look up a Georgia Tech player's stats for a season."""
    player_data = get_player_stats(year, category)
    return get_player_record(player_data, player_name)


# AI helped write this tool so the chatbot can look up opponent history.
def opponent_history_tool(opponent: str, start_year: int) -> dict:
    """Look up Georgia Tech's wins, losses, and ties against an opponent."""
    matchup = get_matchup(opponent, start_year)
    return get_opponent_record(matchup)


# Your agent goes here:
# AI helped create this agent and connect the two football tools.
agent = Agent(
    MODEL,
    instructions="You are a Georgia Tech football assistant. Use the available tools to answer questions about player statistics and Georgia Tech opponent history. Do not make up statistics or results.",
    tools=[player_stats_tool, opponent_history_tool]
)
# AI helped write the Streamlit chat interface.
st.title("Georgia Tech Football AI Agent")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("Ask about Georgia Tech football...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        try:
            result = agent.run_sync(prompt)
            answer = result.output
            # AI helped create a display of the agent's tool calls and results.
            with st.expander("See what the chatbot did"):
                for message in result.all_messages():
                    for part in message.parts:
                        if hasattr(part, "tool_name"):
                            st.write("Tool:", part.tool_name)
                        if hasattr(part, "args"):
                            st.write("Arguments:", part.args)
                        if hasattr(part, "content"):
                            st.write("Results:", part.content)
            st.write(answer)

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )

        except Exception as e:
            st.error(f"Error type: {type(e).__name__}")
            st.error(f"Error details: {repr(e)}")
