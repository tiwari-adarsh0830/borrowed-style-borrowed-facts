#!/bin/bash
# Download and unpack the public Enron corpus (CMU, May 7 2015 release, ~423 MB, 2.6 GB unpacked).
# Kept outside git: data/raw/ is ignored.
set -e
mkdir -p data/raw && cd data/raw
curl -L -o enron_mail_20150507.tar.gz https://www.cs.cmu.edu/~enron/enron_mail_20150507.tar.gz
tar -xzf enron_mail_20150507.tar.gz   # creates data/raw/maildir
