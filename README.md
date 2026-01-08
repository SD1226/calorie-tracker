# Calorie Tracker Web Application

## Overview
The simple web application that helps users track their calorie intake and expenditure. Users can log the food they consume and the steps they take, and the application calculates the calories consumed and burned.

## Installation

### Prerequisites
- Python 3.10+
- Docker

### Steps
1. Clone the repository:
   ```bash
   git clone https://github.com/your-username/calorie-tracker.git
   cd calorie-tracker
   ```
2. Set up environment variables - create a `.env` file in the root directory and add the following:
   ```env
   POSTGRES_USER=your_postgres_user
   POSTGRES_PASSWORD=your_postgres_password
   EDAMAM_APP_ID=your_edamam_app_id
   EDAMAM_APP_KEY=your_edamam_app_key
   ```
3. Running the application - this would build the app image, pull a PosgreSQL image (for database) and launch the containers:
    ```bash
    docker compose up --build
    ```

## Usage
1. Open your browser and navigate to `http://127.0.0.1:8000`.
2. Use the interface to log food items and steps.
3. View the calorie summary on the dashboard.

## Acknowledgments
- [FastAPI](https://fastapi.tiangolo.com/) for the web framework.
- [Edamam API](https://developer.edamam.com/) for nutritional data.
- [UV](https://docs.astral.sh/uv/) python package manager.