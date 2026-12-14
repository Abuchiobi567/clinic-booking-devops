// Jenkins pipeline for the Community Clinic Appointment Booking component.
//
// Stage order: get the code -> prepare tools -> fast tests -> wider tests
// -> quality and security gates -> package -> archive -> Docker image.
// Each stage only runs if every earlier stage passed, so a failed test or
// gate stops the release from being packaged.
//
// This file uses 'sh' for a macOS/Linux Jenkins agent.
// On a Windows agent, replace 'sh' with 'bat' and 'venv/bin/python' with 'venv\Scripts\python'.

pipeline {
    agent any

    options {
        // The Checkout stage below fetches the code, so skip Jenkins' automatic checkout
        skipDefaultCheckout(true)
    }

    triggers {
        // Check GitHub every 5 minutes and build automatically when there is a new commit
        // (a webhook would be instant, but GitHub cannot reach a Jenkins running on a laptop)
        pollSCM('H/5 * * * *')
    }

    environment {
        APP_NAME = 'clinic-booking'
        PYTHON = 'venv/bin/python'
    }

    stages {
        stage('Checkout') {
            steps {
                // Get the Jenkinsfile's own repository and branch from GitHub
                checkout scm
                sh 'git log -1 --oneline'
                script {
                    // Read the release version once so later stages can use it
                    env.APP_VERSION = readFile('VERSION').trim()
                    // Save the exact commit so the release ZIP can record it
                    env.GIT_COMMIT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                }
                echo "Building ${APP_NAME} version ${APP_VERSION}, build #${BUILD_NUMBER}"
            }
        }

        stage('Setup Environment') {
            steps {
                // A fresh virtual environment keeps builds repeatable and isolated
                sh 'rm -rf venv reports dist'
                sh 'python3 -m venv venv'
                sh '${PYTHON} -m pip install --quiet --upgrade pip'
                sh '${PYTHON} -m pip install --quiet -r requirements.txt'
                sh '${PYTHON} --version'
                sh 'mkdir -p reports'
            }
        }

        stage('Unit Tests') {
            steps {
                // Fast, focused checks of each booking rule
                sh '${PYTHON} -m pytest tests/unit -v --junitxml=reports/unit-tests.xml'
            }
        }

        stage('Integration Tests') {
            steps {
                // Checks that the rules and the schedule work together
                sh '${PYTHON} -m pytest tests/integration -v --junitxml=reports/integration-tests.xml'
            }
        }

        stage('Coverage Gate') {
            steps {
                // Quality gate: fail the build if less than 90% of the code is tested
                sh '${PYTHON} -m pytest -q --cov=src --cov-report=term-missing --cov-report=xml:reports/coverage.xml --cov-fail-under=90'
            }
        }

        stage('Security Scan') {
            steps {
                // Security gate: Bandit fails the build on medium or high severity issues
                sh '${PYTHON} -m bandit -r src scripts -ll'
            }
        }

        stage('Package Release') {
            steps {
                // Create the versioned ZIP and its SHA-256 checksum
                sh '${PYTHON} scripts/build_release.py'
            }
        }

        stage('Archive Release') {
            steps {
                // Keep the release files with this build so they can be downloaded later
                archiveArtifacts artifacts: 'dist/*.zip, dist/*.sha256', fingerprint: true
            }
        }

        stage('Docker Build and Run') {
            steps {
                // Build an image tagged with the version and the build number
                sh 'docker build -t ${APP_NAME}:${APP_VERSION} -t ${APP_NAME}:build-${BUILD_NUMBER} .'
                // Run the tests inside the container to prove the image works
                sh 'docker run --rm ${APP_NAME}:build-${BUILD_NUMBER}'
                sh 'docker images ${APP_NAME}'
            }
        }
    }

    post {
        always {
            // Publish test results even when the build fails, to help diagnosis
            junit allowEmptyResults: true, testResults: 'reports/*-tests.xml'
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
        success {
            echo "SUCCESS: ${APP_NAME} ${APP_VERSION} passed all stages. Image: ${APP_NAME}:build-${BUILD_NUMBER}"
        }
        failure {
            echo 'FAILED: open Stage View to find the first failed stage, then read its console log.'
        }
    }
}
