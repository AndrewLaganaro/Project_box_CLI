"""Server.py — exemplo mínimo gerado por 'Project_box_cli Init Repo --setup'.

Sobe um servidor HTTP trivial em HOST:PORT (lidos do ambiente — injetados por
Local_Server.py, Startup.sh/Docker_Server.py, ou pela plataforma em Azure).
Isto é só um esqueleto funcional pra provar o round-trip da CLI de ponta a
ponta (Build_python_local/robot -> Build_docker -> Launch_docker/Server_local).
Troque pelo server real do seu projeto.
"""

import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class ExampleHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()

        Run_env = os.environ.get("RUN_ENV", "?")
        Message = f"👋 Project_box example server — RUN_ENV={Run_env}\n"

        self.wfile.write(Message.encode("utf-8"))


    def log_message(self, format, *args):

        print(f"[Server.py] {self.address_string()} - {format % args}")


if __name__ == "__main__":

    Host = os.environ.get("HOST", "0.0.0.0")
    Port = int(os.environ.get("PORT", "8000"))

    print(f"🚀 Server.py de exemplo escutando em {Host}:{Port}")

    HTTPServer((Host, Port), ExampleHandler).serve_forever()
