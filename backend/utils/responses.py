from flask import jsonify


def ok(data=None, *, status=200, **extra):
    body = {"success": True, "data": data}
    body.update(extra)
    return jsonify(body), status


def created(data=None, **extra):
    return ok(data, status=201, **extra)
