from setuptools import setup, find_packages

setup(
    name="medical-bills-pipeline",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pdfplumber>=0.9.0",
        "pandas>=1.5.0",
    ],
    author="Your Name",
    description="Pipeline to extract medical bills from PDFs",
    python_requires=">=3.8",
)