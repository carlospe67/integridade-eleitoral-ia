"""Gera o Relatório Final em DOCX (e extrai o logo oficial da UFF do PDF de instruções)."""

from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor


NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)


def extract_uff_logo(instructions_pdf: Path, out_logo: Path) -> Path:
    """Extrai o recorte limpo do logotipo da UFF da página 1 do PDF oficial de instruções."""
    out_logo.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(instructions_pdf)
    page = doc[0]
    # O logotipo da UFF fica no canto superior esquerdo da página 1
    clip = fitz.Rect(70, 32, 215, 106)
    pix = page.get_pixmap(clip=clip, dpi=300)
    pix.save(str(out_logo))
    doc.close()
    return out_logo


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run("UFF — Doutorado Profissional em Montagem Industrial | Carlos Augusto Pereira   |   Pág. ")
    run.font.name = "Arial"
    run.font.size = Pt(8.5)
    run.font.color.rgb = MUTED

    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    p._p.append(fldSimple)


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(13)
    r.font.color.rgb = NAVY


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(11.5)
    r.font.color.rgb = DARK


def add_body(doc: Document, text: str, first_line_indent: bool = True, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    if first_line_indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Arial"
        rb.font.size = Pt(11)
        rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(11)
    r.font.color.rgb = DARK


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    rb = p.add_run(bold_prefix)
    rb.bold = True
    rb.font.name = "Arial"
    rb.font.size = Pt(10.5)
    rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK


def add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    right_align_cols: set[int] | None = None,
) -> None:
    right_align_cols = right_align_cols or set()
    pc = doc.add_paragraph()
    pc.paragraph_format.space_before = Pt(8)
    pc.paragraph_format.space_after = Pt(3)
    pc.paragraph_format.keep_with_next = True
    rc = pc.add_run(caption)
    rc.bold = True
    rc.font.name = "Arial"
    rc.font.size = Pt(9.5)
    rc.font.color.rgb = NAVY

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for c_idx, h in enumerate(headers):
        cell = table.rows[0].cells[c_idx]
        set_cell_shading(cell, "1F4E79")
        set_cell_margins(cell, top=70, bottom=70, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if c_idx in right_align_cols else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row in enumerate(rows):
        bg = "F4F7FA" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if c_idx in right_align_cols else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = "Arial"
            r.font.size = Pt(8.5)
            r.font.color.rgb = DARK

    ps = doc.add_paragraph()
    ps.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: Path, caption: str, width_inches: float = 6.1) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(img_path), width=Inches(width_inches))

    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_before = Pt(2)
    pc.paragraph_format.space_after = Pt(10)
    rc = pc.add_run(caption)
    rc.italic = True
    rc.font.name = "Arial"
    rc.font.size = Pt(9.2)
    rc.font.color.rgb = MUTED


def build_report() -> Path:
    course_root = Path(r"d:\TD_Mitre\projeto de IA\ai-course")
    project_root = course_root / "projeto_eleitoral"
    out_3m = project_root / "outputs" / "final_3models"
    fig_dir = out_3m / "figures"
    rel_dir = project_root / "relatorio"
    rel_dir.mkdir(parents=True, exist_ok=True)

    instructions_pdf = course_root / "Instruções Gerais Sobre o Projeto da Disciplina.pdf"
    logo_path = rel_dir / "logo_uff.png"
    extract_uff_logo(instructions_pdf, logo_path)

    synth_metrics = pd.read_csv(project_root / "outputs" / "synthetic_model_comparison.csv")
    real_models = pd.read_csv(out_3m / "real_model_comparison.csv")
    real_pairs = pd.read_csv(out_3m / "real_model_agreement.csv")
    zone_df = pd.read_csv(out_3m / "zone_summary.csv")
    sens_df = pd.read_csv(out_3m / "sensitivity_analysis.csv")

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        section.different_first_page_header_footer = True
        add_page_number_footer(section)

    # ==================== CAPA ====================
    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(12)
    p_logo.paragraph_format.space_after = Pt(14)
    p_logo.add_run().add_picture(str(logo_path), width=Inches(1.85))

    for line, size, bold, color in [
        ("UNIVERSIDADE FEDERAL FLUMINENSE", 13, True, NAVY),
        ("ESCOLA DE ENGENHARIA", 11.5, True, DARK),
        ("DOUTORADO PROFISSIONAL EM MONTAGEM INDUSTRIAL", 11, True, DARK),
        ("DISCIPLINA: INTELIGÊNCIA ARTIFICIAL — FUNDAMENTOS E APLICAÇÕES", 10.5, False, MUTED),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(line)
        r.bold = bold
        r.font.name = "Arial"
        r.font.size = Pt(size)
        r.font.color.rgb = color

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(48)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(10)
    rt = p_title.add_run(
        "DETECÇÃO NÃO SUPERVISIONADA DE ANOMALIAS ESTATÍSTICAS EM RESULTADOS ELEITORAIS AGREGADOS POR SEÇÃO"
    )
    rt.bold = True
    rt.font.name = "Arial"
    rt.font.size = Pt(16)
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(54)
    rs = p_sub.add_run(
        "Estudo Comparativo entre Isolation Forest, Local Outlier Factor e One-Class SVM "
        "nos Municípios de Niterói e São Gonçalo (RJ) — Eleições para Governador (2018–2026)"
    )
    rs.font.name = "Arial"
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = MUTED

    for line in [
        "ALUNO: CARLOS AUGUSTO PEREIRA",
        "PROFESSOR: JOÃO FELIPE MITRE",
        "MODALIDADE: PROJETO INDIVIDUAL",
        "REPOSITÓRIO: https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral",
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(line)
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(11)
        r.font.color.rgb = DARK

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(78)
    rd = p_date.add_run("Niterói, RJ\nDezembro de 2026")
    rd.font.name = "Arial"
    rd.font.size = Pt(11)
    rd.font.color.rgb = MUTED

    doc.add_page_break()

    # ==================== RESUMO (<= 100 PALAVRAS) ====================
    resumo_texto = (
        "Este trabalho investiga a detecção exploratória não supervisionada de anomalias estatísticas em "
        "resultados eleitorais agregados por seção para Governador (1º turno) em Niterói e São Gonçalo (RJ), "
        "integrando bases oficiais do TSE de 2018, 2022 e 2026 (2.982 seções pareadas). Foram comparados "
        "três modelos — Isolation Forest, Local Outlier Factor (LOF) e One-Class SVM — avaliados em "
        "benchmark sintético controlado e nos dados reais. No cenário sintético, LOF (F1=1,00) e Isolation "
        "Forest (F1=0,90) superaram One-Class SVM (F1=0,38). Nos dados reais, o consenso unânime (3/3) "
        "sinalizou 51 seções prioritárias (1,71%), com maior incidência nas zonas 132 e 133 de São Gonçalo."
    )
    n_words = len(resumo_texto.split())
    assert n_words <= 100, f"Resumo excedeu 100 palavras: {n_words}"

    add_heading_1(doc, "RESUMO")
    add_body(doc, resumo_texto, first_line_indent=False)
    add_body(
        doc,
        "Detecção de Anomalias; Aprendizado Não Supervisionado; Isolation Forest; Local Outlier Factor; "
        "One-Class SVM; Integridade Eleitoral; Índice Herfindahl-Hirschman.",
        first_line_indent=False,
        bold_prefix="Palavras-chave: ",
    )

    # ==================== LISTAS DE FIGURAS E TABELAS ====================
    add_heading_1(doc, "LISTA DE FIGURAS")
    fig_list = [
        "Figura 1 — Comparação de desempenho e erros Tipo I/II dos três modelos no benchmark sintético controlado.",
        "Figura 2 — Mapa espacial do cenário sintético controlado (Niterói e São Gonçalo) e detecção por consenso.",
        "Figura 3 — Evolução histórica da concentração de votos (HHI) em 2018, 2022 e 2026 por município.",
        "Figura 4 — Dispersão HHI (2026) versus variação histórica (2026–2022) por nível de consenso dos três modelos.",
        "Figura 5 — Concordância entre pares de modelos (Jaccard e Spearman) e análise de sensibilidade à contaminação.",
        "Figura 6 — Mapa geográfico e ranking das 11 zonas eleitorais de Niterói e São Gonçalo (dados reais TSE 2026).",
        "Figura 7 — Mapa dos 272 locais de votação reais geocodificados (endereços oficiais TSE 2026) por nível de consenso.",
    ]
    for item in fig_list:
        add_body(doc, item, first_line_indent=False)

    add_heading_1(doc, "LISTA DE TABELAS")
    tab_list = [
        "Tabela 1 — Desempenho supervisionado dos modelos no benchmark sintético controlado (n = 200; 10 anômalas).",
        "Tabela 2 — Estatísticas descritivas gerais das eleições de 2026 (1º turno, Governador) por município.",
        "Tabela 3 — Evolução histórica do HHI mediano nas 2.982 seções pareadas em 2018, 2022 e 2026.",
        "Tabela 4 — Resumo dos outliers sinalizados nos dados reais do TSE por modelo e critério de consenso.",
        "Tabela 5 — Concordância entre pares de modelos (Jaccard e Spearman) e análise de sensibilidade.",
        "Tabela 6 — Distribuição dos indicadores e outliers de consenso por Zona Eleitoral (TSE 2026).",
    ]
    for item in tab_list:
        add_body(doc, item, first_line_indent=False)

    doc.add_page_break()

    # ==================== 1. INTRODUÇÃO E CONTEXTUALIZAÇÃO ====================
    add_heading_1(doc, "1. INTRODUÇÃO E CONTEXTUALIZAÇÃO")
    add_body(
        doc,
        "A transparência na divulgação de resultados eleitorais em nível granular — especialmente por "
        "seção eleitoral — constitui um pilar da auditabilidade democrática, permitindo que pesquisadores, "
        "instituições de controle e a sociedade civil verifiquem a consistência da totalização pública. "
        "No Brasil, o Tribunal Superior Eleitoral (TSE) disponibiliza abertamente séries históricas detalhadas "
        "de votação por seção, viabilizando análises quantitativas reproduzíveis em larga escala."
    )
    add_body(
        doc,
        "Entretanto, em regiões metropolitanas densamente povoadas e marcadas por dinâmicas socioespaciais "
        "complexas, como o eixo Niterói–São Gonçalo no Estado do Rio de Janeiro, a simples inspeção visual "
        "ou manual de milhares de seções eleitorais é operacionalmente inviável. Somente nesses dois "
        "municípios, o 1º turno para Governador em 2026 envolveu 3.346 seções e 740.269 votos válidos. "
        "Nesse contexto, técnicas de aprendizado de máquina não supervisionado para detecção de anomalias "
        "oferecem uma abordagem sistemática, objetiva e auditável para identificar desvios estatísticos "
        "multivariados que mereçam priorização em revisões técnicas."
    )
    add_body(
        doc,
        "É fundamental estabelecer desde o início o escopo ético e estatístico deste estudo: uma anomalia "
        "estatística em resultados agregados por seção não constitui prova de irregularidade, coação ou "
        "compra de votos. Fenômenos legítimos — como forte identificação comunitária com lideranças locais, "
        "mudanças na oferta de candidaturas entre pleitos ou rezoneamento eleitoral — também produzem alta "
        "concentração ou saltos históricos. O papel dos modelos de Inteligência Artificial aqui empregados "
        "é exclusivamente gerar escores quantitativos de atipicidade e consenso entre algoritmos para apoiar "
        "triagem técnica e discussão metodológica, sem jamais classificar eleitores ou comunidades."
    )

    # ==================== 2. DESCRIÇÃO DO PROBLEMA ESTUDADO ====================
    add_heading_1(doc, "2. DESCRIÇÃO DO PROBLEMA ESTUDADO")
    add_body(
        doc,
        "O problema central consiste em desenvolver, validar e comparar um pipeline computacional em Python "
        "capaz de detectar seções eleitorais com comportamento estatístico atípico — caracterizado pela "
        "combinação de alta concentração de votos em uma candidatura e variações abruptas ao longo de três "
        "ciclos eleitorais consecutivos (2018, 2022 e 2026) — no 1º turno para Governador em Niterói e "
        "São Gonçalo (RJ)."
    )
    add_body(
        doc,
        "Do ponto de vista técnico e prático, o problema impõe três desafios principais que justificam o uso "
        "de múltiplos algoritmos de detecção de anomalias:"
    )
    add_bullet(
        doc,
        "Ausência de rótulos reais (aprendizado não supervisionado): ",
        "Nos dados oficiais do TSE não existe uma variável-alvo indicando quais seções sofreram interferência "
        "ou anomalia real. Por isso, a avaliação rigorosa exige duas frentes complementares: um benchmark "
        "sintético controlado (com anomalias injetadas conhecidas) e métricas de concordância e sensibilidade "
        "entre famílias distintas de modelos nos dados reais.",
    )
    add_bullet(
        doc,
        "Natureza multivariada e histórica dos desvios: ",
        "Uma seção com concentração elevada em 2026 pode simplesmente refletir um padrão estável já observado "
        "em 2018 e 2022. A combinação conjunta da participação do mais votado, do Índice Herfindahl-Hirschman "
        "(HHI) e das variações históricas (ΔHHI 2022–2018 e ΔHHI 2026–2022) permite distinguir estabilidade "
        "estrutural de mudanças abruptas.",
    )
    add_bullet(
        doc,
        "Trade-off entre sensibilidade e falsos positivos: ",
        "Em processos de triagem para auditoria, excesso de falsos positivos (Erro Tipo I) desperdiça recursos "
        "de verificação, enquanto falsos negativos (Erro Tipo II) deixam escapar casos atípicos relevantes. "
        "Comparar algoritmos de diferentes paradigmas (árvores, densidade local e fronteira por kernel) e "
        "adotar um critério de consenso reduz o viés individual de cada método.",
    )

    # ==================== 3. DESCRIÇÃO DOS MÉTODOS EMPREGADOS ====================
    add_heading_1(doc, "3. DESCRIÇÃO DOS MÉTODOS EMPREGADOS")

    add_heading_2(doc, "3.1 Origem dos Dados e Recorte Experimental")
    add_body(
        doc,
        "Foram utilizadas duas fontes de dados complementares, mantendo total separação entre o experimento "
        "controlado e a análise empírica:"
    )
    add_bullet(
        doc,
        "Bases Oficiais do TSE (dados reais): ",
        "Arquivos públicos de votação por seção do Estado do Rio de Janeiro para 2018, 2022 e 2026 "
        "(votacao_secao_2018_RJ.csv, votacao_secao_2022_RJ.csv e votacao_secao_2026_RJ.csv), obtidos do "
        "Portal de Dados Abertos do TSE. Os arquivos foram filtrados para UF = RJ, 1º turno, cargo = Governador "
        "e municípios de Niterói (código TSE 58653) e São Gonçalo.",
    )
    add_bullet(
        doc,
        "Benchmark Sintético Controlado: ",
        "Base reproduzível com 200 seções simuladas (semente aleatória 42) distribuídas nas caixas geográficas "
        "de Niterói e São Gonçalo, na qual 10 seções (5%) recebem perturbações controladas representando dois "
        "padrões extremos (5 de hiperconcentração e 5 de salto histórico/comparecimento), fornecendo ground "
        "truth exato para cálculo de métricas supervisionadas.",
    )

    add_heading_2(doc, "3.2 Pré-Processamento, Limpeza e Engenharia de Atributos")
    add_body(
        doc,
        "Devido ao grande volume dos arquivos estaduais do TSE, a leitura foi implementada em blocos "
        "(chunksize = 250.000 linhas, codificação cp1252, separador ';'). Após normalização dos nomes de "
        "municípios e validação contra quantidades negativas ou códigos de votação inválidos, os votos "
        "foram agregados pela chave composta (CD_MUNICIPIO, NR_ZONA, NR_SECAO). Os códigos 95 e 96 foram "
        "separados como votos em branco e votos nulos, respectivamente, mantendo-se apenas as candidaturas "
        "nominais no cômputo de votos válidos."
    )
    add_body(
        doc,
        "Para cada seção i no pleito t, foram construídos quatro atributos numéricos observáveis:"
    )
    add_bullet(doc, "Participação do candidato mais votado (share_candidate): ", "razão entre os votos do candidato líder na seção e o total de votos válidos da seção em 2026.")
    add_bullet(doc, "Índice de Concentração HHI (concentration_index): ", "soma dos quadrados das proporções de votos válidos de todas as candidaturas na seção (HHI = Σ p_k²), variando de 1/K (dispersão máxima) a 1,0 (concentração total).")
    add_bullet(doc, "Variação histórica recente (delta_historico): ", "diferença HHI_2026 − HHI_2022 para a mesma chave município/zona/seção.")
    add_bullet(doc, "Variação histórica prévia (delta_historico_previo): ", "diferença HHI_2022 − HHI_2018, capturando a trajetória anterior da seção.")
    add_body(
        doc,
        "Das 3.346 seções registradas em 2026, 3.173 possuíam correspondência em 2018 e 3.043 em 2022, "
        "resultando em 2.982 seções com série histórica completa nos três pleitos (89,1% de cobertura). "
        "As 364 seções sem histórico completo foram explicitamente excluídas da modelagem e contabilizadas "
        "à parte, sem imputação artificial. Antes do treinamento dos modelos, os quatro atributos foram "
        "padronizados via z-score (StandardScaler, média zero e desvio-padrão unitário)."
    )

    add_heading_2(doc, "3.3 Modelos Comparados e Critério de Consenso")
    add_body(
        doc,
        "Para atender à boa prática de comparação entre paradigmas algorítmicos distintos, foram implementados "
        "e comparados três detectores não supervisionados da biblioteca scikit-learn, calibrados com a mesma "
        "taxa nominal de contaminação (5%) como linha de base:"
    )
    add_bullet(
        doc,
        "1. Isolation Forest (IF): ",
        "Método baseado em conjunto de árvores aleatórias (n_estimators = 200, random_state = 42) que isola "
        "observações por partições recursivas; pontos anômalos exigem menos divisões médias para serem isolados.",
    )
    add_bullet(
        doc,
        "2. Local Outlier Factor (LOF): ",
        "Método baseado em densidade local (n_neighbors = 20) que compara a densidade de alcançabilidade de "
        "cada seção com a de seus k vizinhos mais próximos, destacando desvios em relação à vizinhança "
        "imediata no espaço de atributos.",
    )
    add_bullet(
        doc,
        "3. One-Class SVM (OC-SVM): ",
        "Máquina de vetores de suporte de uma classe com kernel gaussiano (RBF, nu = 0,05, gamma = 'scale'), "
        "que ajusta uma fronteira não linear envolvendo a região de maior densidade dos dados normais.",
    )
    add_body(
        doc,
        "Adicionalmente, definiu-se um critério de Consenso entre Modelos: seções sinalizadas por pelo menos "
        "dois dos três algoritmos (≥2/3) são classificadas como consenso parcial, enquanto aquelas apontadas "
        "simultaneamente pelos três métodos (3/3) formam o grupo prioritário de consenso unânime."
    )

    add_heading_2(doc, "3.4 Métricas de Avaliação")
    add_body(
        doc,
        "No benchmark sintético (com rótulos conhecidos), os modelos foram avaliados por Acurácia, Precisão, "
        "Recall, F1-score, área sob a curva ROC (ROC-AUC), Erro Tipo I (falsos positivos) e Erro Tipo II "
        "(falsos negativos). Nos dados reais do TSE, onde não há rótulo verdadeiro, a avaliação comparativa "
        "utilizou: (i) índice de similaridade de Jaccard entre os conjuntos de outliers de cada par de modelos; "
        "(ii) correlação de postos de Spearman (ρ) entre os escores contínuos de anomalia; (iii) análise de "
        "sensibilidade variando a taxa de contaminação em 1%, 3% e 5%; e (iv) agregação geográfica em nível "
        "de zona eleitoral para interpretação territorial."
    )

    # ==================== 4. RESULTADOS E DISCUSSÃO ====================
    add_heading_1(doc, "4. DESCRIÇÃO DOS RESULTADOS OBTIDOS E DISCUSSÃO")

    add_heading_2(doc, "4.1 Validação no Benchmark Sintético Controlado")
    add_body(
        doc,
        "A Tabela 1 e a Figura 1 apresentam o desempenho comparativo dos três modelos e do critério de "
        "consenso no cenário sintético controlado (200 seções, sendo 10 anômalas injetadas). Observa-se "
        "que o LOF atingiu separação perfeita (F1 = 1,00; ROC-AUC = 1,00; zero erros Tipo I e Tipo II), "
        "seguido muito de perto pelo Isolation Forest (F1 = 0,90; ROC-AUC = 0,9995; apenas 1 falso positivo "
        "e 1 falso negativo). Por outro lado, o One-Class SVM apresentou desempenho substancialmente inferior "
        "(F1 = 0,38; 11 erros Tipo I e 5 erros Tipo II), refletindo a sensibilidade da fronteira RBF padrão "
        "à presença de outliers na própria amostra de ajuste (nu = 0,05)."
    )

    t1_rows = []
    for _, r in synth_metrics.iterrows():
        t1_rows.append([
            str(r["model"]),
            f"{r['accuracy']:.2f}",
            f"{r['precision']:.4f}",
            f"{r['recall']:.2f}",
            f"{r['f1_score']:.4f}",
            f"{r['roc_auc']:.4f}",
            f"{int(r['type1_error_fp'])}",
            f"{int(r['type2_error_fn'])}",
        ])
    add_styled_table(
        doc,
        "Tabela 1 — Desempenho supervisionado dos modelos no benchmark sintético controlado (n = 200; 10 anômalas).",
        ["Modelo", "Acurácia", "Precisão", "Recall", "F1-Score", "ROC-AUC", "Erro Tipo I (FP)", "Erro Tipo II (FN)"],
        t1_rows,
        right_align_cols={1, 2, 3, 4, 5, 6, 7},
    )
    add_figure(
        doc,
        fig_dir / "fig1_benchmark_sintetico_modelos.png",
        "Figura 1 — Comparação de métricas de classificação e erros Tipo I/II no benchmark sintético controlado.",
        width_inches=6.2,
    )
    add_figure(
        doc,
        fig_dir / "fig2_mapa_sintetico_deteccao.png",
        "Figura 2 — Mapa espacial do cenário sintético controlado (Niterói e São Gonçalo) destacando os padrões injetados e a detecção por consenso.",
        width_inches=5.8,
    )
    add_body(
        doc,
        "A Figura 2 ilustra espacialmente o comportamento do detector de consenso (≥2/3) sobre a malha "
        "sintética: 9 das 10 anomalias injetadas foram corretamente capturadas com apenas 1 falso positivo, "
        "demonstrando que o consenso preserva a alta precisão do LOF e do Isolation Forest mesmo quando o "
        "terceiro modelo (OC-SVM) gera mais alarmes falsos."
    )

    add_heading_2(doc, "4.2 Análise Descritiva e Evolução Histórica (Dados Reais TSE 2018–2026)")
    add_body(
        doc,
        "Nos dados oficiais de 2026 (Tabela 2), São Gonçalo concentra maior volume eleitoral (2.019 seções e "
        "440.784 votos válidos) e apresenta mediana de participação do candidato mais votado (59,80%) e de "
        "HHI (0,4773) superiores às de Niterói (52,00% e 0,4400, respectivamente). A Tabela 3 e a Figura 3 "
        "evidenciam uma tendência estrutural marcante de aumento da concentração eleitoral nos dois "
        "municípios ao longo dos três pleitos: o HHI mediano praticamente dobrou entre 2018 e 2026 — "
        "passando de 0,2298 para 0,4411 em Niterói (+0,2113 acumulado) e de 0,2228 para 0,4785 em São "
        "Gonçalo (+0,2557 acumulado). Esse achado reforça a importância de incluir a variação histórica "
        "no modelo, pois o aumento generalizado do HHI reflete menor fragmentação de candidaturas no estado, "
        "devendo-se destacar apenas seções que se desviam do padrão regional."
    )

    add_styled_table(
        doc,
        "Tabela 2 — Estatísticas descritivas gerais das eleições de 2026 (1º turno, Governador) por município.",
        ["Município", "Seções", "Votos Válidos", "Brancos", "Nulos", "Mediana Share", "Mediana HHI", "Mediana ΔHHI (26–22)"],
        [
            ["NITERÓI", "1.327", "299.485", "12.006", "18.868", "0,5200", "0,4400", "+0,1136"],
            ["SÃO GONÇALO", "2.019", "440.784", "23.210", "35.728", "0,5980", "0,4773", "+0,0975"],
            ["TOTAL / CONJUNTO", "3.346", "740.269", "35.216", "54.596", "—", "—", "—"],
        ],
        right_align_cols={1, 2, 3, 4, 5, 6, 7},
    )

    add_styled_table(
        doc,
        "Tabela 3 — Evolução histórica do HHI mediano nas 2.982 seções pareadas em 2018, 2022 e 2026.",
        ["Município", "Seções Pareadas", "HHI Mediano 2018", "HHI Mediano 2022", "HHI Mediano 2026", "ΔHHI 2018–2022", "ΔHHI 2022–2026"],
        [
            ["NITERÓI", "1.135", "0,2298", "0,3207", "0,4411", "+0,0867", "+0,1134"],
            ["SÃO GONÇALO", "1.847", "0,2228", "0,3837", "0,4785", "+0,1596", "+0,0974"],
        ],
        right_align_cols={1, 2, 3, 4, 5, 6},
    )

    add_figure(
        doc,
        fig_dir / "fig3_evolucao_historica_hhi.png",
        "Figura 3 — Evolução histórica do Índice Herfindahl-Hirschman (HHI) nas 2.982 seções pareadas de Niterói e São Gonçalo (2018–2026).",
        width_inches=5.9,
    )

    add_heading_2(doc, "4.3 Comparação dos Três Modelos e Consenso nos Dados Reais do TSE")
    add_body(
        doc,
        "A aplicação dos três modelos às 2.982 seções com histórico completo (Tabela 4) evidencia diferenças "
        "importantes de comportamento algorítmico. Enquanto o Isolation Forest seleciona um conjunto de 150 "
        "seções fortemente deslocado para extremos de concentração (HHI mediano de 0,5455 e participação "
        "mediana do mais votado de 69,08%), o LOF e o One-Class SVM capturam também desvios de densidade "
        "local e combinações atípicas de trajetória histórica (HHI mediano de 0,4704 e 0,4793). Ao combinar "
        "os três métodos, obtêm-se 131 seções em consenso parcial (≥2/3, equivalentes a 4,39% da base) e "
        "um núcleo altamente seletivo de 51 seções em consenso unânime (3/3, equivalentes a 1,71%), com "
        "HHI mediano de 0,5174 e participação mediana de 66,23%."
    )

    t4_rows = []
    for _, r in real_models.iterrows():
        t4_rows.append([
            str(r["model"]),
            f"{int(r['outliers'])}",
            f"{r['outlier_pct']:.2f}%",
            f"{r['median_hhi_outliers']:.4f}",
            f"{r['median_delta_outliers']:+.4f}",
            f"{r['median_share_outliers']:.4f}",
        ])
    add_styled_table(
        doc,
        "Tabela 4 — Resumo dos outliers sinalizados nos dados reais do TSE (n = 2.982 seções pareadas, contaminação = 5%).",
        ["Modelo / Critério", "Outliers", "% da Base", "HHI Mediano", "ΔHHI Mediano", "Share Mediano"],
        t4_rows,
        right_align_cols={1, 2, 3, 4, 5},
    )

    t5_rows = []
    for _, r in real_pairs.iterrows():
        t5_rows.append([
            str(r["pair"]),
            f"{int(r['intersection'])}",
            f"{int(r['union'])}",
            f"{r['jaccard']:.3f}",
            f"{r['spearman_rho']:.3f}",
            "< 0,001" if r["spearman_p"] < 0.001 else f"{r['spearman_p']:.4f}",
        ])
    add_styled_table(
        doc,
        "Tabela 5 — Concordância entre pares de modelos nos dados reais do TSE (Jaccard nos outliers e Spearman nos escores).",
        ["Par de Modelos", "Interseção", "União", "Jaccard", "Spearman (ρ)", "p-valor"],
        t5_rows,
        right_align_cols={1, 2, 3, 4, 5},
    )

    add_body(
        doc,
        "Conforme detalhado na Tabela 5 e ilustrado nas Figuras 4 e 5, todos os pares de modelos apresentam "
        "correlação de postos positiva e altamente significativa (Spearman ρ entre 0,494 e 0,637; p < 0,001). "
        "A maior sobreposição discreta ocorre entre LOF e One-Class SVM (Jaccard = 0,518; 102 seções em comum), "
        "enquanto o Isolation Forest se mostra mais seletivo nas caudas globais (Jaccard = 0,205 com LOF e "
        "0,365 com OC-SVM). Na análise de sensibilidade (Figura 5B), o número de seções em consenso unânime "
        "cresce de forma monotônica e previsível conforme a taxa de contaminação varia de 1% (9 seções), "
        "para 3% (32 seções) e 5% (51 seções), confirmando a estabilidade estrutural do ranking."
    )

    add_figure(
        doc,
        fig_dir / "fig4_dispersao_consenso_3modelos.png",
        "Figura 4 — Dispersão HHI (2026) versus variação histórica (2026–2022) nos dados reais do TSE, classificada pelo consenso dos três modelos.",
        width_inches=6.0,
    )
    add_figure(
        doc,
        fig_dir / "fig5_concordancia_sensibilidade.png",
        "Figura 5 — Concordância entre pares de modelos (A) e análise de sensibilidade à taxa de contaminação de 1%, 3% e 5% (B).",
        width_inches=6.2,
    )

    add_heading_2(doc, "4.4 Distribuição Geográfica por Zona Eleitoral e Locais de Votação Reais (TSE 2026)")
    add_body(
        doc,
        "A análise territorial foi conduzida em duas escalas complementares: (i) agregação pelas 11 zonas "
        "eleitorais do recorte (4 em Niterói e 7 em São Gonçalo — Tabela 6 e Figura 6); e (ii) geocodificação "
        "dos 283 locais de votação oficiais presentes no arquivo do TSE de 2026 (colunas NM_LOCAL_VOTACAO e "
        "DS_LOCAL_VOTACAO_ENDERECO) via ArcGIS World Geocoder, alcançando 100% de cobertura (283/283), dos "
        "quais 272 possuem seções pareadas nos três pleitos (Figura 7)."
    )

    t6_rows = []
    for _, r in zone_df.sort_values("consensus_ge2_pct", ascending=False).iterrows():
        t6_rows.append([
            str(r["municipality"]),
            f"Zona {int(r['zone'])}",
            f"{int(r['sections'])}",
            f"{r['median_hhi']:.4f}",
            f"{r['median_delta']:+.4f}",
            f"{int(r['consensus_ge2'])} ({r['consensus_ge2_pct']:.1f}%)",
            f"{int(r['consensus_all3'])}",
        ])
    add_styled_table(
        doc,
        "Tabela 6 — Distribuição dos indicadores e outliers de consenso por Zona Eleitoral (ordenado por % consenso ≥2/3).",
        ["Município", "Zona", "Seções", "HHI Mediano", "ΔHHI Mediano", "Consenso ≥2/3", "Unânime (3/3)"],
        t6_rows,
        right_align_cols={2, 3, 4, 5, 6},
    )

    add_figure(
        doc,
        fig_dir / "fig6_mapa_zonas_niteroi_sg.png",
        "Figura 6 — Mapa geográfico (centróides de referência das zonas eleitorais) e ranking da taxa de outliers de consenso em Niterói e São Gonçalo (TSE 2026).",
        width_inches=6.3,
    )
    add_figure(
        doc,
        fig_dir / "fig7_mapa_locais_reais_tse2026.png",
        "Figura 7 — Distribuição espacial dos 272 locais de votação reais geocodificados (endereços oficiais TSE 2026), destacando 35 locais com consenso unânime (3/3) e 47 com consenso parcial (2/3).",
        width_inches=6.0,
    )
    add_body(
        doc,
        "O resultado territorial mais expressivo surge na comparação intraurbana em São Gonçalo: as Zonas "
        "132 (HHI mediano = 0,5073; 8,2% em consenso ≥2/3; 13 seções unânimes) e 133 (HHI mediano = 0,5254; "
        "7,7% em consenso ≥2/3; 10 seções unânimes) reúnem 23 das 28 seções unânimes de todo o município "
        "(82,1%), contrastando fortemente com zonas vizinhas como a Zona 68 (0,8% em consenso; zero unânimes) "
        "e a Zona 87 (1,1%; 1 unânime). Em Niterói, a distribuição é mais homogênea, com destaque moderado "
        "para as Zonas 72 (7,0%; 6 unânimes) e 144 (5,9%; 8 unânimes). Os 272 locais de votação reais podem "
        "ser explorados interativamente sobre camadas do Google Maps (com nome da escola, endereço, métricas "
        "e link direto para o Google Maps) na página HTML publicada no repositório do projeto: "
        "https://htmlpreview.github.io/?https://github.com/carlospe67/integridade-eleitoral-ia/blob/master/projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html."
    )

    add_heading_2(doc, "4.5 Limitações do Estudo e Considerações Éticas")
    add_body(
        doc,
        "Quatro limitações metodológicas devem orientar a interpretação dos resultados: (1) o pareamento "
        "histórico pela chave município/zona/seção é sensível a rezoneamentos e criação/extinção de seções, "
        "deixando 364 seções (10,9%) fora do modelo; (2) o HHI reflete também a redução ou ampliação no "
        "número de candidaturas competitivas entre 2018, 2022 e 2026; (3) os CSVs de votação por candidato "
        "do TSE não contêm taxa de comparecimento/abstenção, e a geocodificação dos 283 locais de votação "
        "depende da qualidade textual dos endereços oficiais cadastrados; e (4) sob a ótica ética, os "
        "resultados são estritamente descritivos e exploratórios, não podendo ser usados como prova de "
        "ilícito eleitoral ou para rotular territórios e eleitores."
    )

    # ==================== 5. CONCLUSÃO ====================
    add_heading_1(doc, "5. CONCLUSÃO")
    add_body(
        doc,
        "Este projeto demonstrou a viabilidade técnica de construir um pipeline reproduzível e auditável de "
        "detecção não supervisionada de anomalias em resultados eleitorais oficiais do TSE, integrando três "
        "pleitos consecutivos (2018–2026) para Niterói e São Gonçalo. A comparação sistemática entre "
        "Isolation Forest, Local Outlier Factor e One-Class SVM evidenciou que nenhum detector isolado captura "
        "todas as nuances dos dados: no benchmark sintético controlado, LOF (F1 = 1,00) e Isolation Forest "
        "(F1 = 0,90) superaram amplamente o One-Class SVM (F1 = 0,38), enquanto nos dados reais do TSE a "
        "combinação por consenso permitiu reduzir a triagem de 150 alertas individuais por modelo para um "
        "núcleo altamente seletivo de 51 seções unânimes (1,71% da base)."
    )
    add_body(
        doc,
        "A projeção geográfica em nível de zona eleitoral e de locais de votação geocodificados (272 escolas "
        "com histórico completo) revelou forte heterogeneidade territorial, com destaque estatístico para as "
        "Zonas 132 e 133 de São Gonçalo, que concentraram 82,1% dos alertas unânimes do município. Todo o "
        "código-fonte reproduzível, testes automatizados (13/13 aprovados) e mapas interativos em HTML "
        "encontram-se públicos em https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral. "
        "Como trabalhos futuros, recomenda-se integrar os boletins de comparecimento e abstenção do TSE, "
        "aplicar estatística espacial local (Moran/LISA) sobre os locais geocodificados e expandir o recorte "
        "para todos os municípios do Estado do Rio de Janeiro."
    )

    # ==================== 6. REFERÊNCIAS BIBLIOGRÁFICAS (ABNT) ====================
    add_heading_1(doc, "6. REFERÊNCIAS BIBLIOGRÁFICAS")
    refs = [
        "BRASIL. Tribunal Superior Eleitoral (TSE). Repositório de Dados Eleitorais: Resultados das Eleições 2018 — Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2018. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2018. Acesso em: 7 dez. 2026.",
        "BRASIL. Tribunal Superior Eleitoral (TSE). Repositório de Dados Eleitorais: Resultados das Eleições 2022 — Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2022. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2022. Acesso em: 7 dez. 2026.",
        "BRASIL. Tribunal Superior Eleitoral (TSE). Repositório de Dados Eleitorais: Resultados das Eleições 2026 — Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2026. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2026. Acesso em: 7 dez. 2026.",
        "BREUNIG, M. M.; KRIEGEL, H.-P.; NG, R. T.; SANDER, J. LOF: Identifying Density-Based Local Outliers. In: ACM SIGMOD INTERNATIONAL CONFERENCE ON MANAGEMENT OF DATA, 2000, Dallas. Proceedings [...]. New York: ACM, 2000. p. 93–104.",
        "HASTIE, T.; TIBSHIRANI, R.; FRIEDMAN, J. The Elements of Statistical Learning: Data Mining, Inference, and Prediction. 2. ed. New York: Springer, 2009.",
        "HIRSCHMAN, A. O. The Paternity of an Index. The American Economic Review, v. 54, n. 5, p. 761–762, 1964.",
        "JAMES, G.; WITTEN, D.; HASTIE, T.; TIBSHIRANI, R. An Introduction to Statistical Learning: with Applications in R. 2. ed. New York: Springer, 2021.",
        "LIU, F. T.; TING, K. M.; ZHOU, Z.-H. Isolation Forest. In: IEEE INTERNATIONAL CONFERENCE ON DATA MINING (ICDM), 8., 2008, Pisa. Proceedings [...]. Piscataway: IEEE, 2008. p. 413–422.",
        "PEDREGOSA, F. et al. Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, v. 12, p. 2825–2830, 2011.",
        "PEREIRA, C. A. Integridade Eleitoral e Detecção de Anomalias com IA: repositório de código-fonte, dados sintéticos e mapas interativos HTML. GitHub, 2026. Disponível em: https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral. Visualização interativa: https://htmlpreview.github.io/?https://github.com/carlospe67/integridade-eleitoral-ia/blob/master/projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html. Acesso em: 7 dez. 2026.",
        "SCHÖLKOPF, B.; PLATT, J. C.; SHAWE-TAYLOR, J.; SMOLA, A. J.; WILLIAMSON, R. C. Estimating the Support of a High-Dimensional Distribution. Neural Computation, v. 13, n. 7, p. 1443–1471, 2001.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Cm(0.0)
        r = p.add_run(ref)
        r.font.name = "Arial"
        r.font.size = Pt(10)
        r.font.color.rgb = DARK

    out_docx = rel_dir / "Relatorio_Final_IA_Carlos_Augusto_Pereira.docx"
    doc.save(str(out_docx))
    print(f"Relatório DOCX gerado com sucesso em: {out_docx} (Resumo: {n_words} palavras)")
    return out_docx


if __name__ == "__main__":
    build_report()
