
# NHL Analytics Dashboard

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://nhl-dashboard-4myhchx4ivysqpc8v5uajd.streamlit.app/)

An interactive NHL analytics dashboard developed for the Analytics Branch of Northeastern University's Sports Business & Innovation Network (SBIN).

## Overview

This project combines sports analytics, API integration, and interactive data visualization to provide a centralized platform for exploring NHL team and player performance.

Built with Python and Streamlit, the dashboard retrieves live data from the NHL's public web API and transforms it into interactive charts, statistical tables, and performance comparisons.

**[Launch Live Dashboard](https://nhl-dashboard-4myhchx4ivysqpc8v5uajd.streamlit.app/)**

## Features

- Live NHL scoreboard with game status, scores, and shots on goal
- League, conference, and division standings
- Team performance comparisons using points percentage and goal differential
- Player and goaltender statistical leaderboards
- Individual team and player performance analysis
- Interactive Plotly visualizations and statistical tables
- API response caching and manual data refresh functionality

## Technologies

| Technology | Application |
|---|---|
| Python | Application development |
| Streamlit | Interactive dashboard and deployment |
| Pandas | Data processing and transformation |
| Plotly | Interactive data visualization |
| Requests | API integration |
| NHL Web API | Live sports data |

## Data Source

Data is retrieved directly from the NHL's public web API:

https://api-web.nhle.com/v1

API responses are cached for 60 seconds to reduce redundant requests while maintaining access to recent data.

## Installation and Usage

Clone the repository:

```bash
git clone https://github.com/julietkreisel/nhl-dashboard.git
cd nhl-dashboard
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Launch the application locally:

```bash
streamlit run app.py
```

Alternatively, access the deployed application through the live dashboard link above.

