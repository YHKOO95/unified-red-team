from setuptools import setup, find_packages

setup(
    name="unified-red-team",
    version="0.1.0",
    description="Unified LLM Red Teaming Framework (garak + PyRIT combined)",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[],
    extras_require={
        "openai": ["openai>=1.0.0"],
        "huggingface": ["huggingface-hub>=0.20.0", "transformers>=4.36.0"],
        "rest": ["aiohttp>=3.9.0"],
        "all": [
            "openai>=1.0.0",
            "huggingface-hub>=0.20.0",
            "transformers>=4.36.0",
            "aiohttp>=3.9.0",
        ],
    },
)
