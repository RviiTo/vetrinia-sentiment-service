pipeline {
    agent any

    triggers {
        // A local Jenkins can't receive GitHub webhooks, so it polls the repository.
        pollSCM('H/2 * * * *')
    }

    options {
        skipDefaultCheckout()
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 30, unit: 'MINUTES')
    }

    environment {
        IMAGE = 'vetrinia-sentiment-api'
        TEST_IMAGE = "vetrinia-sentiment-api:test-${env.BUILD_NUMBER}"
        TEST_CONTAINER = "vetrinia-tests-${env.BUILD_NUMBER}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Verify model checksum') {
            steps {
                dir('model') {
                    sh 'sha256sum -c sentiment_analysis_model.pkl.sha256'
                }
            }
        }

        stage('Build') {
            steps {
                sh '''
                    docker build --target test -t "$TEST_IMAGE" .
                    docker build --target runtime -t "$IMAGE:$BUILD_NUMBER" .
                '''
            }
        }

        stage('Test') {
            steps {
                // The container is removed only after copying the JUnit report out of it.
                sh '''
                    status=0
                    docker run --name "$TEST_CONTAINER" "$TEST_IMAGE" || status=$?
                    mkdir -p reports
                    docker cp "$TEST_CONTAINER:/app/reports/junit.xml" reports/junit.xml || true
                    docker rm -f "$TEST_CONTAINER" > /dev/null
                    exit $status
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/junit.xml'
                }
            }
        }

        stage('Security scan') {
            steps {
                sh 'docker run --rm "$TEST_IMAGE" pip-audit'
            }
        }

        stage('Deploy') {
            steps {
                // "latest" moves only after tests and scan have passed.
                sh '''
                    docker tag "$IMAGE:$BUILD_NUMBER" "$IMAGE:latest"
                    docker compose up -d --no-deps --no-build --force-recreate api
                '''
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    container=$(docker compose ps -q api)
                    health=unknown
                    for attempt in $(seq 1 20); do
                        health=$(docker inspect -f '{{.State.Health.Status}}' "$container")
                        [ "$health" = "healthy" ] && break
                        sleep 3
                    done
                    if [ "$health" != "healthy" ]; then
                        echo "api container is $health after deploy"
                        docker compose logs --tail 50 api
                        exit 1
                    fi
                    docker compose exec -T api python - < scripts/smoke_test.py
                '''
            }
        }
    }

    post {
        always {
            sh 'docker rmi "$TEST_IMAGE" > /dev/null 2>&1 || true'
        }
        success {
            notifyDiscord('SUCCESS')
        }
        unsuccessful {
            sh 'docker rmi "$IMAGE:$BUILD_NUMBER" > /dev/null 2>&1 || true'
            notifyDiscord(currentBuild.currentResult)
        }
    }
}

def notifyDiscord(String result) {
    // A missing webhook or a Discord outage must not change the build result.
    try {
        withCredentials([string(credentialsId: 'discord-webhook', variable: 'DISCORD_WEBHOOK')]) {
            withEnv(["RESULT=${result}"]) {
                sh '''
                    commit=$(git log -1 --pretty='%h %s' 2>/dev/null || echo unknown)
                    if [ "$RESULT" = "SUCCESS" ]; then color=3066993; else color=15158332; fi
                    jq -n \
                        --arg title "$JOB_NAME #$BUILD_NUMBER: $RESULT" \
                        --arg commit "$commit" \
                        --arg url "${BUILD_URL:-}" \
                        --argjson color "$color" \
                        '{embeds: [{title: $title, color: $color, description: ("Commit: " + $commit)}
                                   + (if $url != "" then {url: $url} else {} end)]}' \
                    | curl -fsS -H "Content-Type: application/json" -d @- "$DISCORD_WEBHOOK" > /dev/null
                '''
            }
        }
    } catch (err) {
        echo "Discord notification not sent: ${err}"
    }
}
