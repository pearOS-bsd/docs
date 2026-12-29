#!/bin/sh
# runs on the Mac VM: writes ~/akm/*
mkdir -p ~/akm; cd ~/akm || exit 1
clang -fobjc-arc -framework Foundation dump.m -o dump && ./dump > methods.tsv
dyld_info -exports /System/Library/Frameworks/AppKit.framework/Versions/C/AppKit > exports-AppKit.txt
dyld_info -exports /System/Library/PrivateFrameworks/UIFoundation.framework/Versions/A/UIFoundation > exports-UIFoundation.txt
python3 apps.py
wc -l methods.tsv exports-*.txt apps.tsv
tar czf akm.tgz methods.tsv exports-*.txt apps.tsv
ls -l akm.tgz
