from setuptools import setup, find_packages

setup(
    name="lcel-mcp-iterator",
    version="0.1.0",
    description="LCEL MCP Iterator for Cpp2 regression analysis with LCEL agents",
    author="Cppfort Team",
    author_email="contact@cppfort.com",
    packages=find_packages(),
    install_requires=[
        "langchain-core>=0.2.0",
        "langchain-openai>=0.1.0",
        "pydantic>=2.0.0",
        "openai>=1.0.0",
        "asyncio",
        "pathlib",
        "subprocess",
        "tempfile",
        "difflib",
        "shutil",
        "json",
    ],
    python_requires=">=3.9",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    entry_points={
        "console_scripts": [
            "lcel-mcp-iterator=lcel_mcp_iterator.main:run",
        ],
    },
)
