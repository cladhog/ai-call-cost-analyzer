from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="ai-call-cost-analyzer",
    version="0.1.0",
    author="August",
    author_email="august@example.com",
    description="A CLI tool to analyze and optimize AI API usage costs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/cladhog/ai-call-cost-analyzer",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Code Generators",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "rich>=13.0.0",
        "astor>=0.8.1",
        "tiktoken>=0.5.0",
        "pathspec>=0.11.0",
    ],
    entry_points={
        "console_scripts": [
            "ai-cost-analyzer=ai_cost_analyzer.cli:main",
        ],
    },
    include_package_data=True,
)
