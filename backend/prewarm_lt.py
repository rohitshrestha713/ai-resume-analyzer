"""
Pre-warm script: downloads and caches the LanguageTool JAR at image build time
so the first analysis request doesn't have to wait for the download.
"""
import language_tool_python

try:
    lt = language_tool_python.LanguageTool('en-US')
    lt.close()
    print('LanguageTool JAR pre-warmed successfully.')
except Exception as e:
    print(f'LanguageTool pre-warm skipped: {e}')
