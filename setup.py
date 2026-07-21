from pathlib import Path
import re

from setuptools import setup, find_packages


def get_version() -> str:
    """Read __version__ without importing the package during build."""
    init_path = Path(__file__).parent / 'dataset_archiving' / '__init__.py'
    contents = init_path.read_text(encoding='utf-8')
    match = re.search(r"^__version__\s*=\s*['\"]([^'\"]+)['\"]", contents, re.MULTILINE)
    if not match:
        raise RuntimeError('Unable to find __version__ in dataset_archiving/__init__.py')
    return match.group(1)

setup(
    name='dataset_archiving',
    version=get_version(),
    packages=find_packages(),
    url='https://github.com/rucool/dataset_archiving',
    author='Laura Nazzaro, Lori Garzio',
    author_email='nazzaro@marine.rutgers.edu, lgarzio@marine.rutgers.edu',
    description='Tools to post-process and prepare datasets for archiving.'
)
