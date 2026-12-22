"""Narration for the PROJECTDEVOPS walkthrough.

Each scene has beats. A beat is one piece of narration ("say", written for the speech engine),
a short on-screen caption ("cap"), and the screen actions ("do") that run while it is spoken.
"""

REPO = "https://github.com/ahmadzeeshan90/PROJECTDEVOPS"
BLOB = REPO + "/blob/main/"
PAGES = "https://ahmadzeeshan90.github.io/PROJECTDEVOPS/"
EC2 = "http://ec2-15-135-70-78.ap-southeast-2.compute.amazonaws.com"

SCENES = [
    {"step": "Introduction", "beats": [
        {"do": [("card", "title")], "cap": "",
         "say": "Hello everyone. My name is Muhammad Ahmad Zeeshan, and my roll number is two two one seven nine nine. "
                "In this video, I will walk you through my DevOps project, step by step."},
        {"do": [], "cap": "",
         "say": "The project is a malware detection system using deep learning and correlation based feature selection, "
                "replicating a research paper from the journal Symmetry."},
        {"do": [], "cap": "",
         "say": "I will explain what each part does, how the parts talk to each other, and how everything is deployed to Amazon Web Services."},
    ]},
    {"step": "Step 1 · Architecture", "beats": [
        {"do": [("card", "arch"), ("arch", ["user", "fe"])], "cap": "The browser loads the Angular frontend, served by nginx in Docker",
         "say": "Let us start with the architecture. The user opens the Angular frontend in a web browser. "
                "Angular is served by engine X, inside a Docker container."},
        {"do": [("arch", ["fe", "gw"])], "cap": "nginx forwards every /api request to the PHP 8.3 gateway",
         "say": "Whenever the frontend needs data or a prediction, engine X forwards every request under slash A P I, "
                "to a P H P eight point three gateway."},
        {"do": [("arch", ["gw", "be"])], "cap": "The gateway validates the request and calls the Flask service with five PyTorch models",
         "say": "The gateway validates the input, caches model information, and forwards the request "
                "to a Python Flask service, where five Pie Torch models are loaded."},
        {"do": [("arch", ["gw", "db", "pma"])], "cap": "Each prediction is saved in MySQL; phpMyAdmin is only reachable on the server",
         "say": "When the model answers, the gateway saves the prediction in a My S Q L database. "
                "P H P My Admin lets us inspect that database, but it is only reachable on the server itself."},
        {"do": [("arch", ["user", "fe", "gw", "be", "db", "pma"])], "cap": "Five containers; the frontend never talks to Python or MySQL directly",
         "say": "So there are five containers in total, and the frontend never talks to Python or to the database directly. Everything goes through the gateway."},
        {"do": [("arch", ["gh", "ci", "ghcr", "ec2", "pages"])], "cap": "GitHub Actions tests and publishes images; EC2 pulls them; Pages hosts a static copy",
         "say": "At the bottom is the delivery pipeline. GitHub Actions tests the code and publishes Docker images, "
                "the Amazon server pulls them automatically, and GitHub Pages hosts a static copy of the frontend."},
    ]},
    {"step": "Step 2 · GitHub repository", "beats": [
        {"do": [("goto", REPO), ("scroll", 350)], "cap": "Repository: Angular in src/, Python in backend/, PHP in gateway/",
         "say": "This is the GitHub repository. The Angular source code is in the S R C folder, "
                "the Python model service is in the backend folder, and the P H P gateway is in the gateway folder. "
                "Each service has its own Dockerfile."},
        {"do": [("scroll", 250)], "cap": "research/ notebook, ansible/ playbook, deploy/ec2 server files",
         "say": "The research folder holds the original Jupyter notebook and the measured results. "
                "The ansible folder contains a playbook, and the deploy folder contains the files for the Amazon server."},
        {"do": [("scroll", 1300)], "cap": "The README documents the dataset, the model and how to run everything",
         "say": "Below the files, the read me documents the whole project."},
    ]},
    {"step": "Step 3 · Docker Compose", "beats": [
        {"do": [("goto", BLOB + "docker-compose.yml#L2-L27")], "cap": "backend: Flask + PyTorch, models mounted read-only, health check",
         "say": "Here is the Docker Compose file that ties the services together. "
                "The backend runs the Flask application, with the trained models mounted read only, and a health check."},
        {"do": [("goto", BLOB + "docker-compose.yml#L29-L51")], "cap": "db: MySQL 8.4; schema.sql creates the predictions table",
         "say": "The database service uses My S Q L eight point four. On the first start, a schema file creates the predictions table. "
                "Its port is bound only to localhost, so it is not exposed to the internet."},
        {"do": [("goto", BLOB + "docker-compose.yml#L68-L95")], "cap": "gateway: starts only when the database and backend are healthy",
         "say": "The gateway service gets the model address and the database connection from environment variables. "
                "It only starts after both the database and the backend report healthy."},
        {"do": [("goto", BLOB + "docker-compose.yml#L96-L123")], "cap": "frontend waits for the gateway; all services share app-network",
         "say": "The frontend waits for the gateway, and all containers share one bridge network, called app network."},
    ]},
    {"step": "Step 4 · PHP gateway", "beats": [
        {"do": [("goto", BLOB + "gateway/src/Gateway.php#L19-L29")], "cap": "Only whitelisted routes reach the model service",
         "say": "This is the P H P gateway. At the top, there is a list of allowed routes. "
                "Only these white listed routes can reach the model service."},
        {"do": [("goto", BLOB + "gateway/src/Gateway.php#L119-L134")], "cap": "Predictions are validated before they reach Python",
         "say": "Prediction requests are validated first. A request with missing or wrong features is rejected here, "
                "before it ever reaches Python."},
        {"do": [("goto", BLOB + "gateway/src/Gateway.php#L155-L181")], "cap": "After a successful prediction, PredictionStore writes it to MySQL",
         "say": "After a successful prediction, the save function uses the prediction store class "
                "to write the input, the result, and the model name into My S Q L."},
        {"do": [("goto", BLOB + "gateway/src/Gateway.php#L183-L206")], "cap": "History and statistics endpoints read from the database",
         "say": "There are also history and statistics endpoints, which read the stored predictions back from the database."},
    ]},
    {"step": "Step 5 · Python model service", "beats": [
        {"do": [("goto", BLOB + "backend/app/services/model_loader.py#L73-L87")], "cap": "PaperDNN: 6 × Dense(50, ReLU) + Dense(2)",
         "say": "In the Flask backend, this is the network from the paper. "
                "It has six dense layers of fifty neurons with Ray Lu activation, and an output layer with two classes, malware or benign."},
        {"do": [("scroll", 300)], "cap": "Five trained models: 33, 27, 24, 21 and 14 features",
         "say": "On startup, the service loads five trained networks, one for each feature configuration: "
                "thirty three, twenty seven, twenty four, twenty one, and fourteen features."},
    ]},
    {"step": "Step 6 · CI/CD with GitHub Actions", "beats": [
        {"do": [("goto", BLOB + ".github/workflows/ci.yml#L18-L58")], "cap": "Job 1: install, validate and build the Angular frontend",
         "say": "Now the C I C D pipeline. The first C I job builds and validates the Angular frontend, "
                "and checks that no dataset or model files are ever published."},
        {"do": [("goto", BLOB + ".github/workflows/ci.yml#L60-L80")], "cap": "Job 2: Python backend tests",
         "say": "The second job runs the tests of the Python backend."},
        {"do": [("goto", BLOB + ".github/workflows/ci.yml#L82-L134")], "cap": "Job 3: PHP gateway unit checks and an end-to-end test",
         "say": "The third job tests the P H P gateway, with unit checks and an end to end test through the real model service."},
        {"do": [("goto", BLOB + ".github/workflows/ci.yml#L136-L170")], "cap": "Job 4: build three images and publish them to GHCR",
         "say": "The last job builds the three Docker images, frontend, backend and gateway, "
                "and publishes them to the GitHub Container Registry."},
        {"do": [("goto", REPO + "/actions"), ("scroll", 300)], "cap": "Actions: CI, Pages deployment and Ansible workflows",
         "say": "The actions page shows the runs of all workflows, including the Pages deployment and Ansible."},
    ]},
    {"step": "Step 7 · Ansible", "beats": [
        {"do": [("goto", BLOB + "ansible/install_monitoring.yml"), ("scroll", 400)], "cap": "Installs monitoring tools in the containers and checks every health endpoint",
         "say": "This is the Ansible playbook. It connects to the running containers, installs monitoring tools such as curl and H top, "
                "and checks that every service answers its health check."},
        {"do": [("goto", BLOB + ".github/workflows/ansible.yml")], "cap": "Run twice in CI: the second run must change nothing (idempotent)",
         "say": "The Ansible workflow starts the full stack, then runs the playbook twice. "
                "The second run must report zero changes, which proves that it is idempotent."},
    ]},
    {"step": "Step 8 · Deployment on AWS EC2", "beats": [
        {"do": [("goto", BLOB + "deploy/ec2/user-data.sh#L11-L33")], "cap": "user-data.sh installs Docker and adds 2 GiB of swap",
         "say": "Next is the deployment to Amazon. When the E C 2 server starts, this user data script installs Docker, "
                "and adds two gigabytes of swap memory for Pie Torch."},
        {"do": [("goto", BLOB + "deploy/ec2/user-data.sh#L35-L41")], "cap": "Random passwords are generated on the server; no secrets in Git",
         "say": "It generates random passwords on the server, in a protected environment file, so no secret is ever stored in Git."},
        {"do": [("goto", BLOB + "deploy/ec2/user-data.sh#L44-L73")], "cap": "A systemd timer pulls new images from GHCR every 5 minutes",
         "say": "Then a system D timer pulls the latest compose file and new images every five minutes, "
                "so every image that C I publishes reaches the server automatically, without S S H keys."},
    ]},
    {"step": "Step 9 · GitHub Pages", "beats": [
        {"do": [("goto", PAGES), ("scroll", 900)], "cap": "GitHub Pages: static build of the Angular frontend",
         "say": "The frontend is also published to GitHub Pages as a static site. "
                "This copy shows the research content, so it can be viewed even without the server."},
    ]},
    {"step": "Step 10 · Live application on AWS EC2", "beats": [
        {"do": [("goto", EC2 + "/"), ("scroll", 1400)], "cap": "Live on EC2: t3.small, Ubuntu 24.04, Sydney region, only port 80 open",
         "say": "Now let us open the live application on Amazon E C 2. The server is a t3 small instance, running Ubuntu "
                "twenty four point zero four, in the Sydney region. Only port eighty is open in its security group."},
        {"do": [("click", "Dataset"), ("scroll", 800)], "cap": "Dataset: 100,000 records, 33 behavioural features, balanced classes",
         "say": "The dataset page shows one hundred thousand records with thirty three features, exactly balanced between malware and benign."},
        {"do": [("click", "Results"), ("scroll", 800)], "cap": "Results: accuracy, precision, recall and F1 for 33, 27, 24, 21 and 14 features",
         "say": "The results page compares the five feature configurations, with accuracy, precision, recall and F one."},
        {"do": [("click", "Model"), ("scroll", 700)], "cap": "Model: the dense PyTorch network used by the backend",
         "say": "And the model page shows the dense neural network that the backend uses."},
    ]},
    {"step": "Step 11 · Live prediction", "beats": [
        {"do": [("click", "Predict"), ("predict_fill",)], "cap": "Entering process counters for the 33-feature model",
         "say": "Now the most important part, a live prediction. On the predict page, I enter some process counters, "
                "such as the priority, the map count, and the total virtual memory."},
        {"do": [("predict_run",)], "cap": "Angular → PHP gateway → PyTorch model → result with class probabilities",
         "say": "When I click run prediction, Angular sends the features to the P H P gateway. "
                "The gateway validates them and forwards them to the Pie Torch model. "
                "The result comes back with the probability of each class."},
        {"do": [("predict_14",)], "cap": "The 14-feature model is a separately trained network",
         "say": "Now I switch to the fourteen feature model, which is a separately trained network, and run the prediction again."},
        {"do": [("history",)], "cap": "Prediction history is loaded from MySQL through the gateway",
         "say": "At the bottom, the prediction history is loaded from My S Q L, through the gateway. "
                "The predictions we just made are already stored in the database."},
    ]},
    {"step": "Step 12 · Gateway API and database", "beats": [
        {"do": [("json", EC2 + "/api/gateway/health")], "cap": "/api/gateway/health: MySQL reachable, PHP 8.3, all 5 models loaded",
         "say": "We can also call the gateway directly. The health endpoint shows that the database is reachable, "
                "that the gateway runs on P H P eight point three, and that all five models are loaded."},
        {"do": [("json", EC2 + "/api/predictions/stats")], "cap": "/api/predictions/stats: totals by result and by model, read from MySQL",
         "say": "The statistics endpoint reads the predictions table, and returns the totals by result and by model."},
        {"do": [("still", "p1.jpg")], "cap": "phpMyAdmin on the server (bound to localhost, never public)",
         "say": "For the database, P H P My Admin runs on the server, but it is bound to localhost, so it is never exposed publicly."},
        {"do": [("still", "p2.jpg")], "cap": "projectdevops database with the predictions table",
         "say": "Here is the project database, with the predictions table."},
        {"do": [("still", "p3.jpg")], "cap": "Rows written by the PHP gateway for each prediction",
         "say": "These are the rows that the gateway wrote for each prediction."},
        {"do": [("still", "p4.jpg")], "cap": "Table structure and indexes",
         "say": "And this is the table structure, with its indexes."},
    ]},
    {"step": "Summary", "beats": [
        {"do": [("card", "end")], "cap": "",
         "say": "To summarize. The project is fully containerized with Docker, tested and published by GitHub Actions, "
                "verified with Ansible, and deployed on Amazon E C 2 with automatic updates."},
        {"do": [], "cap": "",
         "say": "The frontend reaches the models only through the P H P gateway, and every prediction is stored in My S Q L. "
                "Thank you for watching."},
    ]},
]
