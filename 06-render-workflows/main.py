"""
MaestrIA BIM & ISO/ABNT — Render Workflows Starter (Onboarding Step 1).
Demonstra os recursos principais do Render Workflows SDK (Python 1.14+):
  - @app.flow (orquestração durável com checkpoints)
  - await ctx.step(...) (etapas com checkpoint e retry explícito)
  - await ctx.sleep("5s") (pausa durável >= 5s)
  - @app.task + await ctx.invoke(...) (tarefa isolada com política de retry)
"""
from render import FlowContext, Retry, TaskContext, Workflows

app = Workflows()


def validar_memorial_iso(project_name: str) -> dict:
    return {
        "gate": "GATE 0",
        "project": project_name,
        "memorial_iso": "memorial-descritivo-iso-slmb-lo.md",
        "norma": "ISO 21502:2020 / PMBOK",
        "status": "APROVADO",
    }


def validar_carimbo_rt(project_name: str) -> dict:
    return {
        "gate": "GATE 1",
        "project": project_name,
        "instituicao": "UEG / GEINFRA",
        "rt": "JOSEJANE BUENO FAGUNDES",
        "crea_go": "17852/D-GO",
        "rnp": "1008914959",
        "status": "APROVADO",
    }


@app.task(retry=Retry(max_retries=2, wait_duration_ms=1000, backoff_scaling=2.0))
def executar_auditoria_clash_3d(_ctx: TaskContext, project_name: str, rev: str) -> dict:
    """Tarefa isolada que representa o motor de Clash Detection 3D (ISO 16739)."""
    return {
        "gate": "GATE 4",
        "project": project_name,
        "revisao_ifc": rev,
        "clashes_criticos": 0,
        "luvas_nbr_validadas": 58,
        "disciplinas": 16,
        "status": "APROVADO_LO",
    }


@app.flow
async def maestria_onboarding_flow(ctx: FlowContext, project_name: str = "Hospital Escola Veterinario SLMB") -> dict:
    """Fluxo durável demonstrando steps, sleep durável (5s) e invoke de task isolada."""
    retry_cfg = Retry(max_retries=2, wait_duration_ms=1000, backoff_scaling=2.0)

    g0 = await ctx.step("gate_0_memorial_iso", validar_memorial_iso, project_name, retry=retry_cfg)
    g1 = await ctx.step("gate_1_carimbo_rt", validar_carimbo_rt, project_name, retry=retry_cfg)

    # Pausa durável (mínimo 5s conforme especificação do Render Workflows SDK)
    await ctx.sleep("5s")

    # Invocação durável de tarefa isolada
    g4 = await ctx.invoke(executar_auditoria_clash_3d, project_name, "RF.14")

    return {
        "workflow": "maestria_onboarding_flow",
        "project": project_name,
        "gates_executados": [g0, g1, g4],
        "sleep_duravel": "5s concluido",
        "resultado_final": "APROVADO_LO_0_GAPS_BLOQUEANTES",
    }


if __name__ == "__main__":
    app.start()
