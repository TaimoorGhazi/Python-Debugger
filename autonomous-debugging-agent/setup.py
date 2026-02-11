from setuptools import find_packages, setup


setup(
    name="autonomous-debugging-agent",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "langgraph>=0.2.0",
        "langchain>=0.1.0",
        "langchain-groq>=0.0.1",
        "tree-sitter>=0.20.0",
        "tree-sitter-python>=0.20.0",
        "ruff>=0.1.0",
        "docker>=7.0.0",
        "pytest>=7.4.0",
        "coverage>=7.3.0",
        "mlflow>=2.9.0",
        "click>=8.1.0",
        "rich>=13.7.0",
        "loguru>=0.7.0",
        "python-dotenv>=1.0.0",
        "gitpython>=3.1.0",
        "pydantic>=2.5.0",
    ],
    entry_points={
        "console_scripts": [
            "debug-agent=cli.main:cli",
        ]
    },
)
