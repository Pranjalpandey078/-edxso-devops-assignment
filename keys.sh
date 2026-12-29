umask 077
test ! -e .env || exit 1
for key in ALICE BOB OPS; do
    echo "$key=$(openssl rand -hex 24)" >> .env
done
