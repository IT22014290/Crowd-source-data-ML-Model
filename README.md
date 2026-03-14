# Crowd-source Data ML Model

This repository contains a full-stack project for crowd-sourcing data and building machine learning models. It includes a backend API, machine learning scripts, a mobile app, and supporting data and database files.

## Project Structure

- **backend/**: FastAPI backend with routers, services, and database integration
- **ml/**: Machine learning scripts for training, prediction, and feature engineering
- **data/**: Example datasets and scripts for data generation
- **database/**: SQL schema and seed scripts for initializing the database
- **models/**: Pre-trained ML models (joblib format)
- **mobile_app/**: Flutter mobile application for user interaction

## Getting Started

### Prerequisites
- Python 3.8+
- Docker & Docker Compose
- Node.js (for some development tasks)
- Flutter SDK (for mobile app)

### Backend Setup
1. Install Python dependencies:
	```bash
	pip install -r requirements.txt
	```
2. Start the backend server:
	```bash
	cd backend
	uvicorn main:app --reload
	```

### Machine Learning
- Scripts for training and prediction are in the `ml/` directory.
- Pre-trained models are stored in `models/`.

### Database
- SQL schema and seed scripts are in the `database/` directory.
- You can use Docker Compose to start the database and backend together:
	```bash
	docker-compose up
	```

### Mobile App
1. Install Flutter dependencies:
	```bash
	cd mobile_app
	flutter pub get
	```
2. Run the app on an emulator or device:
	```bash
	flutter run
	```

## Contributing
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

## License
[MIT](LICENSE)
