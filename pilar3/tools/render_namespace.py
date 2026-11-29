"""Aísla manifests de Kustomize en tpi-validacion, incluyendo DNS y configuración de la app."""
import argparse
import sys

import yaml


def render(documents, namespace):
    if namespace not in ("tpi", "tpi-validacion"):
        raise ValueError("namespace permitido: tpi o tpi-validacion")
    for document in documents:
        if not document:
            continue
        if namespace == "tpi":
            yield document
            continue
        def replace(value):
            if isinstance(value, dict):
                return {k: namespace if k == "namespace" and v == "tpi" else replace(v) for k, v in value.items()}
            if isinstance(value, list):
                return [replace(v) for v in value]
            return value.replace(".tpi.svc.cluster.local", f".{namespace}.svc.cluster.local") if isinstance(value, str) else value
        document = replace(document)
        if document["kind"] == "Namespace":
            document["metadata"]["name"] = namespace
        else:
            document["metadata"]["namespace"] = namespace
        if document["kind"] == "ConfigMap" and document["metadata"]["name"] == "tpi-config":
            document["data"].update(CHAIN_ID="20261204", GENESIS_TRUST_PROXY_HEADERS="0",
                GATEWAY_PUBLIC_URL=f"http://gateway.{namespace}.svc.cluster.local", NOTIFIER_PUBLIC_URL="")
        # Evita publicar accidentalmente la cadena de pruebas o crear recursos globales.
        if document["kind"] in ("Ingress", "IngressRoute", "ClusterRole", "ClusterRoleBinding", "CustomResourceDefinition"):
            raise ValueError(f"recurso no permitido en validación: {document['kind']}")
        if document["kind"] == "Service" and document.get("spec", {}).get("type", "ClusterIP") != "ClusterIP":
            raise ValueError("los Services de validación deben ser ClusterIP")
        yield document


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("namespace", choices=("tpi", "tpi-validacion"))
    args = parser.parse_args()
    # Materializar primero: un error no debe dejar manifests parcialmente escritos para kubectl apply.
    documents = list(render(yaml.safe_load_all(sys.stdin), args.namespace))
    yaml.safe_dump_all(documents, sys.stdout, sort_keys=False)
