"""El CD de validación no debe apuntar a Redis/RabbitMQ ni namespace de producción."""
import copy
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("render_namespace", ROOT / "pilar3/tools/render_namespace.py")
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def manifests():
    for directory in ("base", "infra", "apps"):
        for path in (ROOT / "pilar3/k8s" / directory).glob("*.yaml"):
            if path.name != "kustomization.yaml":
                yield from (d for d in yaml.safe_load_all(path.read_text()) if d)


def test_validacion_aisla_todos_los_manifiestos_y_dns():
    source = list(manifests())
    before = copy.deepcopy(source)
    rendered = list(renderer.render(source, "tpi-validacion"))
    assert source == before
    for doc in rendered:
        if doc["kind"] == "Namespace":
            assert doc["metadata"]["name"] == "tpi-validacion"
        else:
            assert doc["metadata"]["namespace"] == "tpi-validacion"
        assert ".tpi.svc.cluster.local" not in yaml.safe_dump(doc)
    config = next(d for d in rendered if d["metadata"]["name"] == "tpi-config")
    assert config["data"]["CHAIN_ID"] != "2026"
    assert config["data"]["GENESIS_TRUST_PROXY_HEADERS"] == "0"
    assert "sdmer.dpdns.org" not in yaml.safe_dump(config)
    assert list(renderer.render(source, "tpi")) == source


@pytest.mark.parametrize("document", [
    {"kind": "Ingress", "metadata": {"name": "externo"}},
    {"kind": "Service", "metadata": {"name": "externo"}, "spec": {"type": "LoadBalancer"}},
    {"kind": "ClusterRole", "metadata": {"name": "global"}},
])
def test_validacion_no_publica_endpoint_ni_crea_recursos_globales(document):
    with pytest.raises(ValueError):
        list(renderer.render([document], "tpi-validacion"))


def test_no_acepta_namespace_arbitrario():
    with pytest.raises(ValueError):
        list(renderer.render([], "monitoring"))
