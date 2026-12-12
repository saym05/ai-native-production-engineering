before1, before2: image built from main at 7da681e
after1, after2: image built from backend/48-api-concurrency at b183cce (main 7da681e + the fix)
Order: before1, after1, before2, after2, each 25K then 50K, one session.
