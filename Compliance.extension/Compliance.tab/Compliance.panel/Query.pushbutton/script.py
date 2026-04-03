# -*- coding: utf-8 -*-
# IronPython 3 – NO modern Python 3-only syntax!
import sys, clr
from Autodesk.Revit.UI import TaskDialog
from MM.utils.api import ask_api
from pyrevit import forms

def main():
    question = forms.ask_for_string(
        prompt='Type your compliance question',
        title = 'Compliance QA',
        default = ''
    )
    if not question:
        sys.exit()

    answer = ask_api(question, tags=[])
    TaskDialog.Show('Compliance answer', answer)

if __name__ == '__main__':
    main()
