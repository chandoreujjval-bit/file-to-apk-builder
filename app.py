from flask import Flask, request, render_template, send_file, jsonify
from pathlib import Path
from werkzeug.utils import secure_filename
import shutil, subprocess, uuid, mimetypes, html, zipfile

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / 'android_template'
WORK = ROOT / 'builds'
WORK.mkdir(exist_ok=True)
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

@app.get('/')
def home():
    return render_template('index.html')

@app.post('/build')
def build():
    upload = request.files.get('file')
    app_name = (request.form.get('app_name') or 'My File App').strip()[:35]
    package_name = (request.form.get('package_name') or 'com.generated.myfileapp').strip()
    if not upload or not upload.filename:
        return jsonify(error='Choose a file first.'), 400
    if not all(part.isidentifier() for part in package_name.split('.')) or len(package_name.split('.')) < 2:
        return jsonify(error='Package name must look like com.example.app'), 400
    build_id = uuid.uuid4().hex[:10]
    project = WORK / build_id
    shutil.copytree(TEMPLATE, project)
    assets = project / 'app/src/main/assets'
    filename = secure_filename(upload.filename) or 'uploaded_file'
    upload.save(assets / 'content')
    mime = upload.mimetype or mimetypes.guess_type(filename)[0] or 'application/octet-stream'
    (assets / 'metadata.json').write_text(__import__('json').dumps({'name': app_name, 'filename': filename, 'mime': mime}), encoding='utf-8')
    # Update package and app label
    (project / 'app/build.gradle').write_text((project / 'app/build.gradle').read_text().replace('com.generated.myfileapp', package_name), encoding='utf-8')
    (project / 'app/src/main/AndroidManifest.xml').write_text((project / 'app/src/main/AndroidManifest.xml').read_text().replace('My File App', html.escape(app_name)), encoding='utf-8')
    # Update Kotlin package path and declaration
    java_root = project / 'app/src/main/java/com/builder/generated'
    new_java = project / 'app/src/main/java' / Path(*package_name.split('.'))
    new_java.mkdir(parents=True, exist_ok=True)
    kotlin = java_root / 'MainActivity.kt'
    new_kotlin = new_java / 'MainActivity.kt'
    new_kotlin.write_text(kotlin.read_text().replace('package com.builder.generated', 'package ' + package_name), encoding='utf-8')
    shutil.rmtree(java_root.parents[2], ignore_errors=True) if False else None
    (project / 'app/build.gradle').write_text((project / 'app/build.gradle').read_text().replace("namespace 'com.builder.generated'", "namespace '" + package_name + "'"), encoding='utf-8')
    # Build via installed Gradle; Android SDK must be configured on server.
    try:
        proc = subprocess.run(['gradle', '--no-daemon', 'assembleDebug'], cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        shutil.rmtree(project, ignore_errors=True)
        return jsonify(error='APK build tools are not installed/configured on this server yet. This project requires Gradle and Android SDK.', details=str(e)), 503
    apk = project / 'app/build/outputs/apk/debug/app-debug.apk'
    if proc.returncode != 0 or not apk.exists():
        log = proc.stdout[-6000:] if proc.stdout else 'No build log.'
        shutil.rmtree(project, ignore_errors=True)
        return jsonify(error='APK build failed. Check Android SDK/Gradle configuration.', details=log), 500
    return send_file(apk, as_attachment=True, download_name=secure_filename(app_name.replace(' ', '_')) + '.apk', mimetype='application/vnd.android.package-archive')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
