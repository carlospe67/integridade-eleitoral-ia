"""Gera a Apresentação Final editável em PPTX (16:9, 18 slides, calibrada para 22-25 min)."""

from __future__ import annotations

import re
from pathlib import Path

import qrcode
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK_NAVY = RGBColor(0x14, 0x33, 0x52)
ACCENT = RGBColor(0xD9, 0x5F, 0x02)
TEAL = RGBColor(0x2E, 0x8B, 0x57)
LIGHT_BG = RGBColor(0xF4, 0xF7, 0xFA)
DARK_TEXT = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x5A, 0x65, 0x70)
LINK_BLUE = RGBColor(0x0B, 0x57, 0xD0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def load_slide_notes(roteiro_path: Path) -> dict[int, str]:
    """Extrai os textos de narração por slide a partir de video/roteiro_apresentacao_20min.md."""
    text = roteiro_path.read_text(encoding="utf-8")
    pattern = re.compile(r"^##\s+Slide\s+(\d+)\s*[-–]\s*([^\n]+)\n+(.*?)(?=^##\s+|\Z)", re.M | re.S)
    notes: dict[int, str] = {}
    for m in pattern.finditer(text):
        num = int(m.group(1))
        heading = m.group(2).strip()
        body = m.group(3).strip()
        notes[num] = f"Slide {num} - {heading}\n\n{body}"
    return notes


def set_speaker_notes(slide, note_text: str) -> None:
    if not note_text:
        return
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = note_text


def add_hyperlink_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str, str | None]],
    font_size: int = 13.5,
) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (bold_part, text_part, url) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        p.line_spacing = 1.2
        r0 = p.add_run()
        r0.text = "▸ "
        r0.font.name = "Arial"
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = ACCENT

        if bold_part:
            r1 = p.add_run()
            r1.text = bold_part
            r1.font.name = "Arial"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = DARK_TEXT

        r2 = p.add_run()
        r2.text = text_part
        r2.font.name = "Arial"
        r2.font.size = Pt(font_size)
        if url:
            r2.font.color.rgb = LINK_BLUE
            r2.font.underline = True
            r2.hyperlink.address = url
        else:
            r2.font.color.rgb = DARK_TEXT


def add_header(slide, title: str, subtitle: str | None, logo_path: Path, slide_num: int, total: int) -> None:
    # Faixa superior azul-marinho
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    # Linha fina laranja
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), Inches(13.333), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()

    # Título
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(10.6), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Arial"
    r.font.size = Pt(23)
    r.font.bold = True
    r.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.name = "Arial"
        r2.font.size = Pt(11.5)
        r2.font.color.rgb = RGBColor(0xD8, 0xE6, 0xF3)

    # Logo UFF em caixa branca discreta no canto superior direito
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(11.55), Inches(0.14), Inches(1.45), Inches(0.66))
    badge.fill.solid()
    badge.fill.fore_color.rgb = WHITE
    badge.line.fill.background()
    slide.shapes.add_picture(str(logo_path), Inches(11.65), Inches(0.19), height=Inches(0.55))

    # Rodapé
    fb = slide.shapes.add_textbox(Inches(0.55), Inches(7.10), Inches(12.2), Inches(0.30))
    fp = fb.text_frame.paragraphs[0]
    fr = fp.add_run()
    fr.text = f"UFF / TEQ - Inteligência Artificial | Carlos Augusto Pereira   •   Slide {slide_num} / {total}"
    fr.font.name = "Arial"
    fr.font.size = Pt(9.5)
    fr.font.color.rgb = MUTED


def add_bullets(slide, left: float, top: float, width: float, height: float, items: list[tuple[str, str]], font_size: int = 16) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (bold_part, normal_part) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        p.line_spacing = 1.2
        r0 = p.add_run()
        r0.text = "▸ "
        r0.font.name = "Arial"
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = ACCENT

        if bold_part:
            r1 = p.add_run()
            r1.text = bold_part
            r1.font.name = "Arial"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = DARK_TEXT

        r2 = p.add_run()
        r2.text = normal_part
        r2.font.name = "Arial"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = DARK_TEXT


def add_kpi_card(slide, left: float, top: float, width: float, height: float, value: str, label: str, accent_color=NAVY) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT_BG
    card.line.color.rgb = accent_color
    card.line.width = Pt(1.5)

    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = value
    r1.font.name = "Arial"
    r1.font.size = Pt(28)
    r1.font.bold = True
    r1.font.color.rgb = accent_color

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(4)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = "Arial"
    r2.font.size = Pt(12)
    r2.font.color.rgb = DARK_TEXT


def add_table(slide, left: float, top: float, width: float, height: float, headers: list[str], rows: list[list[str]], font_size: int = 12) -> None:
    shape = slide.shapes.add_table(1 + len(rows), len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    for c, h in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if c > 0 else PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = "Arial"
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        bg = LIGHT_BG if r_idx % 2 == 1 else WHITE
        for c, val in enumerate(row):
            cell = table.cell(r_idx + 1, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c > 0 else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = "Arial"
            r.font.size = Pt(font_size - 0.5)
            r.font.color.rgb = DARK_TEXT


def build_presentation() -> Path:
    project_root = Path(r"d:\TD_Mitre\projeto de IA\ai-course\projeto_eleitoral")
    fig_dir = project_root / "outputs" / "final_3models" / "figures"
    logo_path = project_root / "relatorio" / "logo_uff.png"
    slides_dir = project_root / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    TOTAL = 21
    slide_notes = load_slide_notes(project_root / "video" / "roteiro_apresentacao_20min.md")
    repo_url = "https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral"
    map_html_url = (
        "https://carlospe67.github.io/integridade-eleitoral-ia/"
        "projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html"
    )

    # ---------- SLIDE 1: CAPA ----------
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = DARK_NAVY
    bg.line.fill.background()

    band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.45))
    band.fill.solid()
    band.fill.fore_color.rgb = WHITE
    band.line.fill.background()

    s1.shapes.add_picture(str(logo_path), Inches(0.6), Inches(0.22), height=Inches(0.98))

    # Emblema TEQ (Departamento de Engenharia Química e de Petróleo - UFF)
    teq_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.65), Inches(0.25), Inches(2.1), Inches(0.92))
    teq_box.fill.solid()
    teq_box.fill.fore_color.rgb = NAVY
    teq_box.line.color.rgb = ACCENT
    teq_box.line.width = Pt(2)
    tf_teq = teq_box.text_frame
    tf_teq.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_teq = tf_teq.paragraphs[0]
    p_teq.alignment = PP_ALIGN.CENTER
    r_teq = p_teq.add_run()
    r_teq.text = "TEQ / UFF"
    r_teq.font.name = "Arial"
    r_teq.font.size = Pt(20)
    r_teq.font.bold = True
    r_teq.font.color.rgb = WHITE
    p_teq2 = tf_teq.add_paragraph()
    p_teq2.alignment = PP_ALIGN.CENTER
    r_teq2 = p_teq2.add_run()
    r_teq2.text = "Eng. Química e de Petróleo"
    r_teq2.font.name = "Arial"
    r_teq2.font.size = Pt(9)
    r_teq2.font.color.rgb = RGBColor(0xD8, 0xE6, 0xF3)

    inst = s1.shapes.add_textbox(Inches(2.8), Inches(0.22), Inches(7.6), Inches(1.05))
    p_inst = inst.text_frame.paragraphs[0]
    p_inst.alignment = PP_ALIGN.CENTER
    r_inst = p_inst.add_run()
    r_inst.text = "UNIVERSIDADE FEDERAL FLUMINENSE - ESCOLA DE ENGENHARIA\nDoutorado Profissional em Montagem Industrial\nDisciplina: Inteligência Artificial - Fundamentos e Aplicações"
    r_inst.font.name = "Arial"
    r_inst.font.size = Pt(13)
    r_inst.font.bold = True
    r_inst.font.color.rgb = DARK_NAVY

    acc = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.45), Inches(13.333), Inches(0.09))
    acc.fill.solid()
    acc.fill.fore_color.rgb = ACCENT
    acc.line.fill.background()

    title_box = s1.shapes.add_textbox(Inches(0.85), Inches(2.15), Inches(11.6), Inches(2.3))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    pt.alignment = PP_ALIGN.LEFT
    rt = pt.add_run()
    rt.text = "Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção"
    rt.font.name = "Arial"
    rt.font.size = Pt(31)
    rt.font.bold = True
    rt.font.color.rgb = WHITE

    ps = tf_t.add_paragraph()
    ps.space_before = Pt(16)
    rs = ps.add_run()
    rs.text = "Comparação entre Isolation Forest, Local Outlier Factor (LOF) e One-Class SVM\nNiterói e São Gonçalo (RJ) - Eleições para Governador (2018, 2022 e 2026)"
    rs.font.name = "Arial"
    rs.font.size = Pt(17)
    rs.font.color.rgb = RGBColor(0xD8, 0xE6, 0xF3)

    meta = s1.shapes.add_textbox(Inches(0.85), Inches(5.35), Inches(11.6), Inches(1.5))
    pm = meta.text_frame.paragraphs[0]
    rm = pm.add_run()
    rm.text = "Aluno: Carlos Augusto Pereira (Projeto Individual - Doutorado Profissional)\nProfessor: Prof. Dr. João Felipe Mitre\nGitHub: https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral\nNiterói, RJ - Dezembro de 2026"
    rm.font.name = "Arial"
    rm.font.size = Pt(15.5)
    rm.font.color.rgb = WHITE

    # ---------- SLIDE 2: AGENDA ----------
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Da pergunta aos limites da resposta", "Estrutura alinhada ao relatório técnico (duração estimada: 22–25 minutos)", logo_path, 2, TOTAL)
    add_bullets(s2, 0.8, 1.55, 11.7, 5.1, [
        ("Pergunta: ", "como três algoritmos enxergam os mesmos dados?"),
        ("Dados públicos e simulação: ", "avaliações com finalidades distintas."),
        ("Métodos: ", "isolamento, densidade local e fronteira de uma classe."),
        ("Resultados: ", "acertos conhecidos na simulação; concordância nos dados eleitorais."),
        ("Ementa: ", "Aprendizagem de Máquina, Avaliação de Modelos e Visualização."),
    ], font_size=19)

    # ---------- SLIDE 3: CONTEXTUALIZAÇÃO ----------
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "1. Introdução e Contextualização", "Por que aplicar detecção de anomalias em dados eleitorais públicos?", logo_path, 3, TOTAL)
    add_kpi_card(s3, 0.7, 1.4, 3.7, 1.45, "3.346", "Seções eleitorais em 2026\n(Niterói + São Gonçalo)", NAVY)
    add_kpi_card(s3, 4.8, 1.4, 3.7, 1.45, "740.269", "Votos válidos processados\n(1º turno - Governador)", TEAL)
    add_kpi_card(s3, 8.9, 1.4, 3.7, 1.45, "3 Ciclos", "Série histórica integrada\n(2018, 2022 e 2026)", ACCENT)
    add_bullets(s3, 0.7, 3.25, 11.9, 3.6, [
        ("Escala operacional: ", "A inspeção manual uniforme de milhares de seções é inviável; modelos estatísticos permitem priorizar auditorias técnicas com critério reproduzível."),
        ("Transparência e reprodutibilidade: ", "O Portal de Dados Abertos do TSE permite auditoria independente utilizando apenas código aberto e dados públicos."),
        ("Premissa ética fundamental: ", "Anomalia estatística NÃO é prova de crime, coação ou compra de votos - trata-se de sinal exploratório para revisão humana especializada."),
    ], font_size=16)

    # ---------- SLIDE 4: PROBLEMA E JUSTIFICATIVA ----------
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "2. Problema Estudado e Desafios Técnicos", "Formulação como problema de aprendizado não supervisionado multivariado", logo_path, 4, TOTAL)
    add_bullets(s4, 0.75, 1.45, 11.8, 5.2, [
        ("Objetivo acadêmico: ", "Comparar três detectores de anomalias: mecanismos, parâmetros, resultados e limites em dados públicos."),
        ("Desafio 1 - Ausência de ground truth real: ", "Simulação: gabarito conhecido. Dados eleitorais: descrição e concordância, sem medir acurácia eleitoral."),
        ("Desafio 2 - Contexto histórico: ", "Indicadores históricos descrevem mudanças; não isolam causas nem controlam diferenças regionais."),
        ("Desafio 3 - Viés algorítmico individual: ", "O consenso restringe a lista de alertas; não garante menor erro em dados sem gabarito."),
    ], font_size=17)

    # ---------- SLIDE 5: ORIGEM DOS DADOS ----------
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "3.1 Origem dos Dados e Recorte Experimental", "Separação estrita entre validação sintética e análise oficial do TSE", logo_path, 5, TOTAL)
    add_table(s5, 0.7, 1.4, 11.9, 2.5,
              ["Base de Dados", "Escopo", "Volume", "Finalidade no Projeto"],
              [
                  ["TSE 2018 (RJ)", "1º turno, Governador, NIT + SG", "3.173 seções pareadas", "Referência histórica inicial (HHI 2018)"],
                  ["TSE 2022 (RJ)", "1º turno, Governador, NIT + SG", "3.043 seções pareadas", "Transição histórica (ΔHHI 2022–2018)"],
                  ["TSE 2026 (RJ)", "1º turno, Governador, NIT + SG", "3.346 seções (2.982 completas)", "Base principal de modelagem e análise"],
                  ["Base Sintética", "Simulação controlada (seed=42)", "200 seções (10 anômalas)", "Benchmark supervisionado (F1, ROC-AUC, FP/FN)"],
              ], font_size=13)
    add_bullets(s5, 0.7, 4.3, 11.9, 2.5, [
        ("Integridade da base: ", "A ausência de qualquer CSV do TSE dispara erro explícito; não há substituição automática por dados simulados."),
        ("Cobertura histórica real: ", "2.982 de 3.346 seções (89,1%) possuem série completa nos 3 pleitos; as 364 restantes ficam fora do modelo e são reportadas à parte."),
    ], font_size=15.5)

    # ---------- SLIDE 6: PRÉ-PROCESSAMENTO E ATRIBUTOS ----------
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "3.2 Pré-Processamento e Engenharia de Atributos", "Pipeline em blocos (chunking) e construção dos 4 indicadores observáveis", logo_path, 6, TOTAL)
    add_bullets(s6, 0.7, 1.3, 5.7, 5.4, [
        ("Leitura em blocos: ", "chunksize = 250.000 linhas (encoding cp1252, sep=';') para eficiência de memória nos CSVs estaduais."),
        ("Limpeza e validação: ", "Normalização de nomes municipais, validação de votos não negativos e separação de brancos (95) e nulos (96)."),
        ("Pareamento histórico: ", "Chave composta (CD_MUNICIPIO, NR_ZONA, NR_SECAO) entre 2018, 2022 e 2026."),
        ("Padronização: ", "StandardScaler (média 0, desvio-padrão 1) antes do ajuste dos 3 detectores."),
    ], font_size=15.5)
    add_table(s6, 6.65, 1.4, 6.05, 4.6,
              ["Atributo", "Definição Matemática / Escopo"],
              [
                  ["share_candidate", "Proporção de votos válidos do candidato mais votado na seção (2026)."],
                  ["concentration_index (HHI)", "Índice Herfindahl-Hirschman: Σ (p_k)² sobre todas as candidaturas válidas em 2026."],
                  ["delta_historico", "Variação recente da concentração: HHI(2026) − HHI(2022)."],
                  ["delta_historico_previo", "Variação histórica anterior: HHI(2022) − HHI(2018)."],
              ], font_size=13)

    # ---------- SLIDE 7: OS 3 MODELOS COMPARADOS ----------
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "3.3 Modelos Comparados e Critério de Consenso", "Três paradigmas distintos de detecção de anomalias (scikit-learn)", logo_path, 7, TOTAL)
    add_table(s7, 0.65, 1.4, 12.0, 3.3,
              ["Modelo", "Paradigma Algorítmico", "Hiperparâmetros Principais", "Pergunta Didática"],
              [
                  ["Isolation Forest (IF)", "Árvores de isolamento aleatórias", "n_estimators=200, contamination=0,05, seed=42", "Quantos cortes separam uma observação?"],
                  ["Local Outlier Factor (LOF)", "Densidade local (k-vizinhos)", "n_neighbors=20, contamination=0,05", "É menos densa que os vizinhos nos atributos?"],
                  ["One-Class SVM (RBF)", "Fronteira não linear por kernel", "RBF; nu=0,05; gamma='scale'. Nu não é taxa exata de alertas.", "Fica fora da fronteira aprendida?"],
              ], font_size=13)
    add_bullets(s7, 0.7, 5.05, 11.9, 1.9, [
        ("Consenso majoritário (≥2 de 3): ", "Dois ou três votos: regra de seleção, não validação."),
        ("Critério de Consenso Unânime (3 de 3): ", "Três votos: subconjunto mais restritivo, sem prova de irregularidade."),
    ], font_size=16)

    # ---------- SLIDE 8: NIVELAMENTO VISUAL DOS 3 ALGORITMOS ----------
    s8_vis = prs.slides.add_slide(blank)
    add_header(s8_vis, "Nivelamento Visual: Como Cada Algoritmo Enxerga os Dados", "Exemplo didático ilustrativo (2D): três fronteiras distintas sobre exatamente os mesmos pontos", logo_path, 8, TOTAL)
    s8_vis.shapes.add_picture(str(fig_dir / "fig_nivelamento_3modelos.png"), Inches(0.42), Inches(1.18), width=Inches(12.5))
    add_bullets(s8_vis, 0.65, 5.75, 12.1, 1.35, [
        ("Por que comparar os três? ", "Isolation Forest isola por cortes globais; LOF cria 'ilhas' de densidade local; One-Class SVM ajusta uma fronteira suave que pode capturar pontos de borda."),
    ], font_size=14.5)

    # ---------- SLIDE 9: MÉTRICAS DE AVALIAÇÃO ----------
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "3.4 Estratégia de Avaliação e Métricas", "Avaliação em duas camadas: benchmark supervisionado + consistência empírica", logo_path, 9, TOTAL)
    add_bullets(s8, 0.7, 1.4, 5.7, 5.2, [
        ("Camada 1 - Benchmark Sintético (com ground truth):", ""),
        ("Acurácia, Precisão e Recall: ", "Medem acerto global, pureza dos alertas e cobertura das anomalias injetadas."),
        ("F1-Score e ROC-AUC: ", "Equilíbrio entre precisão/recall e qualidade global do ranking de escores."),
        ("Erro Tipo I (FP) e Erro Tipo II (FN): ", "Quantificam diretamente alarmes falsos vs. anomalias não detectadas."),
    ], font_size=15.5)
    add_bullets(s8, 6.75, 1.4, 5.9, 5.2, [
        ("Camada 2 - Dados Reais do TSE (não supervisionado):", ""),
        ("Similaridade de Jaccard: ", "Sobreposição discreta (interseção / união) entre os alertas de cada par de modelos."),
        ("Correlação de Spearman (ρ): ", "Concordância monotônica entre os rankings contínuos de escores (com p-valor)."),
        ("Análise de Sensibilidade: ", "Efeito dos parâmetros de 1%, 3% e 5%; não comprova estabilidade."),
    ], font_size=15.5)

    # ---------- SLIDE 10: BENCHMARK SINTÉTICO - RESULTADOS ----------
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "4.1 Benchmark Sintético - Comparação Quantitativa", "Resultados deste cenário sintético e destas configurações - não superioridade geral", logo_path, 10, TOTAL)
    s9.shapes.add_picture(str(fig_dir / "fig1_benchmark_sintetico_modelos.png"), Inches(0.55), Inches(1.18), width=Inches(12.2))

    # ---------- SLIDE 11: BENCHMARK SINTÉTICO - MAPA ----------
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "4.1 Benchmark Sintético - Mapa Espacial de Detecção", "Visualização controlada em Niterói e São Gonçalo (9/10 anomalias capturadas pelo consenso)", logo_path, 11, TOTAL)
    s10.shapes.add_picture(str(fig_dir / "fig2_mapa_sintetico_deteccao.png"), Inches(0.65), Inches(1.15), height=Inches(5.75))
    add_bullets(s10, 9.55, 1.65, 3.4, 4.8, [
        ("LOF neste cenário: ", "F1 = 1,00; 0 FP e 0 FN."),
        ("Isolation Forest: ", "F1 = 0,90; ROC-AUC = 0,9995 (1 FP, 1 FN)."),
        ("One-Class SVM: ", "F1 = 0,38 (11 FP, 5 FN). A causa não foi isolada experimentalmente."),
        ("Consenso ≥2/3: ", "F1 = 0,90; 1 FP e 1 FN. Resultado restrito à simulação."),
    ], font_size=14)

    # ---------- SLIDE 12: DADOS REAIS - DESCRITIVA ----------
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "4.2 Dados Reais TSE (2026) - Panorama por Município", "1º turno para Governador em Niterói e São Gonçalo (3.346 seções)", logo_path, 12, TOTAL)
    add_table(s11, 0.65, 1.4, 12.0, 2.2,
              ["Município", "Seções", "Votos Válidos", "Brancos", "Nulos", "Share Mediano", "HHI Mediano", "ΔHHI (26–22)"],
              [
                  ["NITERÓI", "1.327", "299.485", "12.006", "18.868", "0,5200", "0,4400", "+0,1136"],
                  ["SÃO GONÇALO", "2.019", "440.784", "23.210", "35.728", "0,5980", "0,4773", "+0,0975"],
                  ["TOTAL", "3.346", "740.269", "35.216", "54.596", "-", "-", "-"],
              ], font_size=13)
    add_bullets(s11, 0.7, 4.1, 11.9, 2.7, [
        ("Maior concentração em São Gonçalo: ", "Mediana do candidato líder chega a 59,8% (HHI = 0,4773), frente a 52,0% em Niterói (HHI = 0,4400)."),
        ("Mudança observada do HHI: ", "HHI maior não prova sua causa; quantidade e distribuição de candidaturas influenciam o índice."),
        ("Implicação metodológica: ", "O ajuste é global: não controla automaticamente diferenças entre municípios e zonas."),
    ], font_size=15.5)

    # ---------- SLIDE 13: EVOLUÇÃO HISTÓRICA DO HHI ----------
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "4.2 Evolução Histórica da Concentração (2018–2026)", "O HHI mediano praticamente dobrou em 8 anos nas 2.982 seções pareadas", logo_path, 13, TOTAL)
    s12.shapes.add_picture(str(fig_dir / "fig3_evolucao_historica_hhi.png"), Inches(0.55), Inches(1.25), width=Inches(8.85))
    add_bullets(s12, 9.65, 1.75, 3.25, 4.7, [
        ("Niterói (n=1.135): ", "0,2298 (2018) → 0,3207 (2022) → 0,4411 (2026)."),
        ("São Gonçalo (n=1.847): ", "0,2228 (2018) → 0,3837 (2022) → 0,4785 (2026)."),
        ("Caudas superiores: ", "Outliers visíveis atingem HHI > 0,60 em 2026."),
    ], font_size=14)

    # ---------- SLIDE 14: COMPARAÇÃO DOS 3 MODELOS NOS DADOS REAIS ----------
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "4.3 Comparação dos 3 Modelos nos Dados Reais (TSE)", "Resumo quantitativo dos alertas individuais e por consenso (n = 2.982 seções)", logo_path, 14, TOTAL)
    add_table(s13, 0.65, 1.35, 12.0, 3.25,
              ["Modelo / Critério", "Outliers", "% da Base", "HHI Mediano", "ΔHHI Mediano", "Share Mediano"],
              [
                  ["Isolation Forest", "150", "5,03%", "0,5455", "+0,0925", "69,08%"],
                  ["Local Outlier Factor (LOF)", "150", "5,03%", "0,4704", "+0,0998", "57,44%"],
                  ["One-Class SVM (RBF)", "149", "5,00%", "0,4793", "+0,0979", "58,89%"],
                  ["Consenso Parcial (≥2 de 3)", "131", "4,39%", "0,4797", "+0,0971", "58,89%"],
                  ["Consenso Unânime (3 de 3)", "51", "1,71%", "0,5174", "+0,0996", "66,23%"],
              ], font_size=13.5)
    add_bullets(s13, 0.7, 4.95, 11.9, 1.9, [
        ("Mecanismos diferentes: ", "Isolamento (IF), densidade local (LOF) e fronteira de uma classe (SVM). Vizinhos não são geográficos."),
        ("Lista mais restritiva: ", "51 seções no consenso unânime (1,71%). Consenso não mede correção dos alertas."),
    ], font_size=15.5)

    # ---------- SLIDE 15: DISPERSÃO DE CONSENSO ----------
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "4.3 Mapa de Dispersão: HHI vs. Variação Histórica", "Projeção de dois atributos: o modelo utiliza quatro; nem todo alerta aparece isolado", logo_path, 15, TOTAL)
    s14.shapes.add_picture(str(fig_dir / "fig4_dispersao_consenso_3modelos.png"), Inches(1.45), Inches(1.12), height=Inches(5.85))

    # ---------- SLIDE 16: CONCORDÂNCIA E SENSIBILIDADE ----------
    s15 = prs.slides.add_slide(blank)
    add_header(s15, "4.3 Concordância entre Modelos e Sensibilidade", "Concordância e sensibilidade não são prova de correção ou estabilidade", logo_path, 16, TOTAL)
    s15.shapes.add_picture(str(fig_dir / "fig5_concordancia_sensibilidade.png"), Inches(0.55), Inches(1.22), width=Inches(12.2))

    # ---------- SLIDE 17: MAPA GEOGRÁFICO POR ZONA ELEITORAL ----------
    s16 = prs.slides.add_slide(blank)
    add_header(s16, "4.4 Distribuição Geográfica por Zona Eleitoral (TSE 2026)", "Zonas 132 e 133 de São Gonçalo concentram 82,1% dos alertas unânimes do município", logo_path, 17, TOTAL)
    s16.shapes.add_picture(str(fig_dir / "fig6_mapa_zonas_niteroi_sg.png"), Inches(0.45), Inches(1.12), width=Inches(12.4))

    # ---------- SLIDE 18: MAPA DOS 272 LOCAIS DE VOTAÇÃO REAIS GEOCODIFICADOS ----------
    s17_geo = prs.slides.add_slide(blank)
    add_header(s17_geo, "4.4 Mapa dos Locais de Votação Reais Geocodificados", "283 locais geocodificados; 272 com histórico - cobertura não garante exatidão", logo_path, 18, TOTAL)
    s17_geo.shapes.add_picture(str(fig_dir / "fig7_mapa_locais_reais_tse2026.png"), Inches(0.55), Inches(1.15), height=Inches(5.75))
    add_bullets(s17_geo, 9.55, 1.55, 3.45, 5.2, [
        ("35 locais (vermelho): ", "Pelo menos 1 seção em consenso unânime (3/3)."),
        ("47 locais (laranja): ", "Sem consenso unânime; pelo menos 1 seção com exatamente 2 votos."),
        ("190 locais (azul): ", "Sem consenso majoritário; não significa regularidade certificada."),
        ("Mapa Interativo HTML: ", "Publicado no GitHub com camadas do Google Maps (Ruas/Satélite) e popup por escola."),
    ], font_size=13.5)

    # ---------- SLIDE 19: LIMITAÇÕES E CONSIDERAÇÕES ÉTICAS ----------
    s17 = prs.slides.add_slide(blank)
    add_header(s17, "5. Limitações do Estudo e Considerações Éticas", "Transparência metodológica e responsabilidade no uso de IA em dados públicos", logo_path, 19, TOTAL)
    add_bullets(s17, 0.75, 1.35, 11.8, 5.4, [
        ("Pareamento histórico (89,1%): ", "Rezoneamentos e criação/extinção de seções deixam 364 seções fora da série de 3 pleitos (sem imputação artificial)."),
        ("Oferta de candidaturas: ", "Mudanças no número de candidatos competitivos entre 2018, 2022 e 2026 afetam diretamente o nível basal do HHI."),
        ("Dados complementares: ", "Os CSVs de votação por seção do TSE não trazem taxa de comparecimento/abstenção; a geocodificação dos 283 locais depende da padronização dos endereços oficiais."),
        ("Limite ético inegociável: ", "Outliers estatísticos são descritivos e exploratórios - nunca devem ser apresentados como acusação, prova de crime ou estigma territorial."),
    ], font_size=16)

    # ---------- SLIDE 20: CONCLUSÃO E REPOSITÓRIO ----------
    s18 = prs.slides.add_slide(blank)
    add_header(s18, "6. Conclusão, Repositório Público e Trabalhos Futuros", "Síntese dos achados, reprodutibilidade no GitHub e visualização interativa", logo_path, 20, TOTAL)
    add_bullets(s18, 0.75, 1.30, 11.8, 3.3, [
        ("Aprendizado principal: ", "Na simulação publicada: LOF F1=1,00; IF F1=0,90; SVM F1=0,38. Na base eleitoral: 51 alertas unânimes, sem gabarito."),
        ("Interpretação territorial: ", "Diferenças descritivas dependem dos atributos e do ajuste global; mapas não validam os alertas."),
        ("Execução e documentação: ", "Código e materiais públicos; suíte pytest conferida (13/13 aprovados) e metadados dos CSVs validados."),
    ], font_size=15.5)
    add_hyperlink_bullets(s18, 0.75, 4.65, 11.8, 2.3, [
        ("Repositório GitHub: ", repo_url, repo_url),
        ("Mapa Interativo (HTML - clique para abrir): ", "Abrir mapa interativo dos 272 locais reais (Google Maps)", map_html_url),
        ("Trabalhos futuros: ", "Múltiplas sementes, estabilidade por reamostragem, avaliação fora da amostra e controle territorial.", None),
    ], font_size=14)

    # ---------- SLIDE 21: DEMONSTRAÇÃO DO MAPA INTERATIVO ----------
    s20 = prs.slides.add_slide(blank)
    add_header(s20, "Demonstração do Mapa Interativo (HTML / Google Maps)", "Visualização exploratória dos 272 locais de votação reais com camadas do Google Maps", logo_path, 21, TOTAL)
    s20.shapes.add_picture(str(fig_dir / "fig8_demo_mapa_interativo_html.jpg"), Inches(0.55), Inches(1.18), width=Inches(8.55))
    add_hyperlink_bullets(s20, 9.35, 1.25, 3.60, 3.35, [
        ("Camadas: ", "Google Maps (Ruas) e Satélite + Ruas, com filtros por consenso.", None),
        ("Popup: ", "Escola, endereço TSE, seções pareadas, HHI, share, ΔHHI e link direto.", None),
        ("Uso exploratório: ", "Visualização dos resultados - não atribui irregularidade.", None),
        ("Link direto: ", "Abrir mapa HTML interativo", map_html_url),
    ], font_size=12.5)

    # Gera e insere QR Code para o mapa interativo (facilita acesso para quem assiste ao vídeo)
    qr_path = fig_dir / "qr_mapa_interativo.png"
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(map_html_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#143352", back_color="white")
    qr_img.save(str(qr_path))

    qr_box = s20.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.55), Inches(4.58), Inches(3.15), Inches(2.38))
    qr_box.fill.solid()
    qr_box.fill.fore_color.rgb = LIGHT_BG
    qr_box.line.color.rgb = NAVY
    qr_box.line.width = Pt(1.2)

    s20.shapes.add_picture(str(qr_path), Inches(10.22), Inches(4.68), width=Inches(1.80))

    qr_lbl = s20.shapes.add_textbox(Inches(9.62), Inches(6.50), Inches(3.00), Inches(0.42))
    p_qr = qr_lbl.text_frame.paragraphs[0]
    p_qr.alignment = PP_ALIGN.CENTER
    r_qr = p_qr.add_run()
    r_qr.text = "Aponte a câmera para navegar no mapa"
    r_qr.font.name = "Arial"
    r_qr.font.size = Pt(10.5)
    r_qr.font.bold = True
    r_qr.font.color.rgb = NAVY

    # Injeta a narração do roteiro nas Anotações (Speaker Notes) de todos os 20 slides
    for idx, slide in enumerate(prs.slides, start=1):
        set_speaker_notes(slide, slide_notes.get(idx, ""))

    out_pptx = slides_dir / "Apresentacao_IA_Carlos_Augusto_Pereira.pptx"
    prs.save(str(out_pptx))
    print(f"Apresentação PPTX gerada com sucesso em: {out_pptx} ({TOTAL} slides, {len(slide_notes)} anotações)")
    return out_pptx


if __name__ == "__main__":
    build_presentation()
