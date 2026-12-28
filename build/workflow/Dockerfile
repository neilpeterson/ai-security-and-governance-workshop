# One image for all three hosts. Foundry starts it as it is; Container Apps gives it a command instead.
FROM python:3.12-slim-bookworm

ADD https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb /tmp/microsoft.deb
RUN dpkg -i /tmp/microsoft.deb && rm /tmp/microsoft.deb \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt requirements-host.txt ./
RUN pip install --no-cache-dir -r requirements-host.txt
COPY exceptions_workflow ./exceptions_workflow

# Traces must not carry contract text, and drafts are written outside the code.
ENV PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1 \
    OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=false \
    WORKFLOW_STATE=/tmp/workflow-state

RUN useradd --create-home agent
USER agent
EXPOSE 8088
CMD ["python", "-m", "exceptions_workflow.host"]
