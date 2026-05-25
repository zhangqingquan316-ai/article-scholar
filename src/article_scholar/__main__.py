"""`python -m article_scholar ...` equals `article-scholar ...`（入口一致）。"""

from article_scholar.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
