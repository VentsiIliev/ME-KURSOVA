import html
import os
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from runner import DEFAULT_INPUTS, generate_pdf, reducer_calc


HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))


def render_form(error_message=""):
    defaults = {
        key: html.escape(str(value), quote=True)
        for key, value in DEFAULT_INPUTS.items()
    }
    error_html = ""
    if error_message:
        error_html = (
            '<div class="error">'
            f"{html.escape(error_message)}"
            "</div>"
        )

    return f"""<!doctype html>
<html lang="bg">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Генератор на курсов проект</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f4f0e8;
      --panel: #fffdf8;
      --ink: #1e1b18;
      --muted: #6f675d;
      --line: #d6cbbb;
      --accent: #9e5c2f;
      --accent-2: #7d4520;
      --error-bg: #fce8e6;
      --error-ink: #8a1f17;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "DejaVu Sans", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, #efe3cf 0, transparent 28%),
        linear-gradient(135deg, #f6f2ea, var(--bg));
      min-height: 100vh;
    }}
    main {{
      width: min(760px, calc(100% - 32px));
      margin: 40px auto;
      padding: 28px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 20px;
      box-shadow: 0 18px 50px rgba(65, 47, 31, 0.08);
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: clamp(28px, 4vw, 40px);
      line-height: 1.05;
    }}
    p {{
      margin: 0 0 24px;
      color: var(--muted);
      line-height: 1.5;
    }}
    form {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }}
    label {{
      display: grid;
      gap: 8px;
      font-size: 14px;
      font-weight: 700;
    }}
    label.full {{
      grid-column: 1 / -1;
    }}
    input {{
      width: 100%;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 12px;
      font: inherit;
      color: var(--ink);
      background: #fff;
    }}
    input:focus {{
      outline: 2px solid color-mix(in srgb, var(--accent) 35%, white);
      border-color: var(--accent);
    }}
    .actions {{
      grid-column: 1 / -1;
      display: flex;
      align-items: center;
      gap: 12px;
      margin-top: 8px;
    }}
    button {{
      border: 0;
      border-radius: 999px;
      padding: 13px 20px;
      font: inherit;
      font-weight: 700;
      color: #fff;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      cursor: pointer;
    }}
    .hint {{
      color: var(--muted);
      font-size: 14px;
    }}
    .error {{
      margin-bottom: 18px;
      padding: 12px 14px;
      border-radius: 12px;
      background: var(--error-bg);
      color: var(--error-ink);
      font-weight: 700;
    }}
    @media (max-width: 640px) {{
      main {{
        margin: 20px auto;
        padding: 20px;
      }}
      form {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <h1>Генератор на PDF за курсов проект</h1>
    <p>Попълни параметрите и формата ще генерира PDF.</p>
    {error_html}
    <form method="post" action="/generate">
      <label>
        Име на студент
        <input name="student_name" value="{defaults['student_name']}" required>
      </label>
      <label>
        Факултетен номер
        <input name="fac_num" value="{defaults['fac_num']}" inputmode="numeric" pattern="[0-9]{{6}}" required>
      </label>
      <label>
        Специалност
        <input name="specialnost" value="{defaults['specialnost']}" required>
      </label>
      <label>
        Група
        <input name="grupa" value="{defaults['grupa']}" required>
      </label>
      <label>
        Ръководител
        <input name="rakovoditel" value="{defaults['rakovoditel']}" required>
      </label>
      <label>
        Схема
        <input name="scheme" type="number" min="1" value="{defaults['scheme']}" required>
      </label>
      <label>
        КПД η
        <input name="eta" type="number" min="0.01" max="1" step="0.01" value="{defaults['eta']}" required>
      </label>
      <label>
        Z1
        <input name="z1" type="number" min="10" step="1" value="{defaults['z1']}" required>
      </label>
      <label>
        Термообработка z1
        <input name="heat1" value="{defaults['heat1']}" required>
      </label>
      <label>
        Термообработка z2
        <input name="heat2" value="{defaults['heat2']}" required>
      </label>
      <label>
        HRC z1
        <input name="hrc1" type="number" min="1" step="1" value="{defaults['hrc1']}" required>
      </label>
      <label>
        HRC z2
        <input name="hrc2" type="number" min="1" step="1" value="{defaults['hrc2']}" required>
      </label>
      <div class="actions">
        <button type="submit">Генерирай PDF</button>
        <span class="hint">Файлът ще се изтегли веднага след генерирането.</span>
      </div>
    </form>
  </main>
</body>
</html>
"""


class ReducerRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return
        self._send_html(render_form())

    def do_POST(self):
        if self.path != "/generate":
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return

        try:
            params = self._parse_form()
            result = reducer_calc(
                fac_num=params["fac_num"],
                student_name=params["student_name"],
                specialnost=params["specialnost"],
                grupa=params["grupa"],
                rakovoditel=params["rakovoditel"],
                scheme=params["scheme"],
                eta=params["eta"],
                z1=params["z1"],
                mat1=DEFAULT_INPUTS["mat1"],
                mat2=DEFAULT_INPUTS["mat2"],
                heat1=params["heat1"],
                heat2=params["heat2"],
                hrc1=params["hrc1"],
                hrc2=params["hrc2"],
            )
            pdf_bytes = self._build_pdf(result)
        except Exception as exc:
            self._send_html(render_form(str(exc)), status=HTTPStatus.BAD_REQUEST)
            return

        filename = f"kursov_proekt_reduktor_{params['fac_num']}.pdf"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(pdf_bytes)))
        self.end_headers()
        self.wfile.write(pdf_bytes)

    def log_message(self, format_, *args):
        return

    def _parse_form(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(content_length).decode("utf-8")
        data = parse_qs(body, keep_blank_values=True)

        def get_text(name):
            return data.get(name, [""])[0].strip()

        return {
            "student_name": get_text("student_name"),
            "fac_num": get_text("fac_num"),
            "specialnost": get_text("specialnost"),
            "grupa": get_text("grupa"),
            "rakovoditel": get_text("rakovoditel"),
            "scheme": int(get_text("scheme")),
            "eta": float(get_text("eta")),
            "z1": int(get_text("z1")),
            "heat1": get_text("heat1"),
            "heat2": get_text("heat2"),
            "hrc1": int(get_text("hrc1")),
            "hrc2": int(get_text("hrc2")),
        }

    def _build_pdf(self, result):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
            pdf_path = tmp_file.name

        try:
            generate_pdf(result, pdf_path)
            with open(pdf_path, "rb") as generated:
                return generated.read()
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)

    def _send_html(self, content, status=HTTPStatus.OK):
        payload = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main():
    server = ThreadingHTTPServer((HOST, PORT), ReducerRequestHandler)
    print(f"Open http://{HOST}:{PORT} to fill in the report parameters.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
