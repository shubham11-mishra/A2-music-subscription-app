export const BACKEND_URLS = {
  lambda: "https://lbblum4r3i.execute-api.us-east-1.amazonaws.com/dev",
  ec2: "http://34.228.17.228:5000",
  ecs: "http://52.90.231.102:5000",
};

// Change only this value when you want to test another backend:
// "lambda", "ec2", or "ecs"
export const ACTIVE_BACKEND = "ecs";

export const API_BASE_URL = BACKEND_URLS[ACTIVE_BACKEND];