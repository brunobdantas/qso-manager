# App Android

O app não tem código próprio de logbook. Ele leva o backend (`backend/app`) e a interface (`frontend/dist`) do computador e os roda no celular:

- `build_bundle.py` junta backend, pacotes Python e interface em `app/src/main/assets/server.zip`;
- `Server.java` descompacta esse arquivo na primeira abertura e inicia o Python (Chaquopy);
- `python/server.py` sobe o backend em `127.0.0.1`, e só a tela do app tem o cookie que ele exige;
- `MainActivity.java` mostra a interface num WebView.

Só entram pacotes Python puros (`requirements.txt`). Por isso o app usa pydantic 1, adaptado em `python/pydantic_compat.py`, e a criptografia do próprio Android, em `python/keystore.py`. Ao mudar o backend, rode os testes também nesse conjunto: `python mobile/python/run_backend_tests.py mobile/build/server/deps`.

## Gerar o APK

Requer Python 3.13, Node 22, JDK 21, Gradle 8.14 e o Android SDK.

```
cd frontend && npm ci && npm run build && cd ..
python mobile/build_bundle.py
cd mobile && gradle assembleRelease
```

## Assinatura

O Android só atualiza um app por cima se a assinatura for a mesma. O CI usa os segredos `ANDROID_KEYSTORE_B64` (arquivo PKCS12 em base64, chave `qso-manager`) e `ANDROID_KEYSTORE_PASSWORD`. Sem eles, cada versão sai com uma chave temporária e é preciso desinstalar a anterior.
