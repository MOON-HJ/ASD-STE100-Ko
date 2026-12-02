# 캐시 서버 재시작

이 문서는 API 서버의 캐시를 비우는 절차입니다. 캐시는 Redis에 있습니다. 절차는 배포 서버에서 실행합니다.

## 절차

1. 배포 서버에 `ssh deploy@api-01`로 접속하세요.
2. `pm2 restart api`를 실행하세요.
3. `redis-cli FLUSHDB`를 실행하세요.
4. `curl -s localhost:3000/health`의 응답이 `ok`인지 확인하세요.

## 주의

운영 Redis에서 `FLUSHALL`을 실행하지 마세요. 이 명령은 세션 데이터까지 지웁니다.

응답이 `ok`가 아니면 `pm2 logs api`의 마지막 50줄을 확인하세요. 원인을 찾지 못하면 담당자에게 로그를 전달하세요.
