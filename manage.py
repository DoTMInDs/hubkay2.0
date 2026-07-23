#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    try:
        req_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
        if os.path.exists(req_path):
            with open(req_path, 'rb') as f:
                content = f.read()
            if content.startswith(b'\xff\xfe') or content.startswith(b'\xfe\xff'):
                text = content.decode('utf-16')
                # Clean up any potential NUL bytes or weird spacing
                text = text.replace('\x00', '')
                with open(req_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                print(">>> Automatically converted requirements.txt from UTF-16 to UTF-8.")
    except Exception as e:
        print(f">>> Failed to convert requirements.txt: {e}")

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hubkay.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
