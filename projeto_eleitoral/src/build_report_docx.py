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
    run = p.add_run("UFF - Doutorado Profissional em Montagem Industrial | Carlos Augusto Pereira   |   Pág. ")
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
        ("DISCIPLINA: INTELIGÊNCIA ARTIFICIAL - FUNDAMENTOS E APLICAÇÕES", 10.5, False, MUTED),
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
        "nos Municípios de Niterói e São Gonçalo (RJ) - Eleições para Governador (2018–2026)"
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
        "Este trabalho compara Isolation Forest, Local Outlier Factor e One-Class SVM na detecção "
        "exploratória de anomalias em indicadores eleitorais agregados. A versão publicada usa dados "
        "do TSE de 2018, 2022 e 2026, com 2.982 seções pareadas, e uma simulação controlada. "
        "Na simulação, os F1 foram 0,90, 1,00 e 0,38, respectivamente. Na base eleitoral, o consenso "
        "unânime sinalizou 51 seções (1,71%). Sem rótulos independentes, concordância não comprova "
        "irregularidade. O projeto relaciona aprendizagem de máquina, avaliação e visualização, com "
        "explicitação dos limites interpretativos."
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
        "Figura 1 - Comparação de desempenho e erros Tipo I/II dos três modelos no benchmark sintético controlado.",
        "Figura 2 - Mapa espacial do cenário sintético controlado (Niterói e São Gonçalo) e detecção por consenso.",
        "Figura 3 - Evolução histórica da concentração de votos (HHI) em 2018, 2022 e 2026 por município.",
        "Figura 4 - Dispersão HHI (2026) versus variação histórica (2026–2022) por nível de consenso dos três modelos.",
        "Figura 5 - Concordância entre pares de modelos (Jaccard e Spearman) e análise de sensibilidade à contaminação.",
        "Figura 6 - Mapa geográfico e ranking das 11 zonas eleitorais de Niterói e São Gonçalo (dados reais TSE 2026).",
        "Figura 7 - Mapa dos 272 locais de votação reais geocodificados (endereços oficiais TSE 2026) por nível de consenso.",
    ]
    for item in fig_list:
        add_body(doc, item, first_line_indent=False)

    add_heading_1(doc, "LISTA DE TABELAS")
    tab_list = [
        "Tabela 1 - Desempenho supervisionado dos modelos no benchmark sintético controlado (n = 200; 10 anômalas).",
        "Tabela 2 - Estatísticas descritivas gerais das eleições de 2026 (1º turno, Governador) por município.",
        "Tabela 3 - Evolução histórica do HHI mediano nas 2.982 seções pareadas em 2018, 2022 e 2026.",
        "Tabela 4 - Resumo dos outliers sinalizados nos dados reais do TSE por modelo e critério de consenso.",
        "Tabela 5 - Concordância entre pares de modelos nos dados reais do TSE (Jaccard e Spearman).",
        "Tabela 6 - Distribuição dos indicadores e outliers de consenso por Zona Eleitoral (TSE 2026).",
    ]
    for item in tab_list:
        add_body(doc, item, first_line_indent=False)

    doc.add_page_break()

    # ==================== 1. INTRODUÇÃO E CONTEXTUALIZAÇÃO ====================
    add_heading_1(doc, "1. INTRODUÇÃO E CONTEXTUALIZAÇÃO")
    add_body(
        doc,
        "A divulgação de resultados eleitorais por seção é uma das bases da auditabilidade pública. "
        "No Brasil, o Tribunal Superior Eleitoral (TSE) disponibiliza séries históricas abertas de "
        "votação por seção, o que permite a pesquisadores e instituições verificar a consistência "
        "da totalização com código reproduzível."
    )
    add_body(
        doc,
        "Em regiões metropolitanas populosas, como o eixo Niterói e São Gonçalo (RJ), a inspeção "
        "manual de milhares de seções não é viável. Somente nesses dois municípios, o 1º turno para "
        "Governador em 2026 reuniu 3.346 seções e 740.269 votos válidos. Métodos de aprendizado de "
        "máquina não supervisionado oferecem uma forma sistemática e reproduzível de identificar "
        "combinações atípicas de indicadores eleitorais para análise técnica."
    )
    add_body(
        doc,
        "Uma anomalia estatística em resultados agregados por seção não é prova de irregularidade, "
        "coação ou compra de votos. Fenômenos legítimos (como forte identificação local com uma "
        "liderança, mudanças na oferta de candidaturas entre pleitos ou rezoneamento eleitoral) "
        "também geram alta concentração ou saltos históricos. Os modelos usados neste estudo geram "
        "apenas escores exploratórios de atipicidade e listas de consenso para discussão metodológica, "
        "sem classificar eleitores ou comunidades."
    )

    # ==================== 2. DESCRIÇÃO DO PROBLEMA ESTUDADO ====================
    add_heading_1(doc, "2. DESCRIÇÃO DO PROBLEMA ESTUDADO")
    add_body(
        doc,
        "O objetivo central é comparar o comportamento de três métodos de aprendizagem de máquina para "
        "detecção de anomalias em indicadores eleitorais agregados, usando dados públicos e uma "
        "simulação controlada, com análise de mecanismos, parâmetros, concordância, sensibilidade e "
        "limites interpretativos. O domínio de aplicação é o 1º turno para Governador em Niterói e "
        "São Gonçalo, integrando 2018, 2022 e 2026. A finalidade acadêmica é estudar os algoritmos e "
        "sua avaliação, não comprovar irregularidades eleitorais."
    )
    add_body(
        doc,
        "O problema envolve três desafios que justificam o uso de múltiplos detectores:"
    )
    add_bullet(
        doc,
        "Ausência de rótulos reais (aprendizado não supervisionado): ",
        "Nos dados oficiais do TSE não há variável-alvo indicando quais seções tiveram anomalia real. "
        "Por isso, a avaliação usa duas frentes: uma simulação controlada (com alterações injetadas "
        "conhecidas) e métricas de concordância e sensibilidade entre famílias distintas de modelos "
        "nos dados reais.",
    )
    add_bullet(
        doc,
        "Natureza multivariada e histórica: ",
        "Os atributos combinam participação do mais votado, concentração dos votos e mudanças entre pleitos. "
        "A mesma chave município/zona/seção não garante a mesma composição do eleitorado ao longo do tempo. "
        "O ajuste global não controla automaticamente diferenças legítimas entre territórios, e as mudanças "
        "observadas não estabelecem causalidade.",
    )
    add_bullet(
        doc,
        "Sensibilidade e falsos positivos: ",
        "Na simulação, falsos positivos são observações não alteradas que foram sinalizadas; falsos "
        "negativos são alterações injetadas que o detector não encontrou. Nos dados eleitorais sem "
        "rótulos independentes, esses erros não podem ser medidos diretamente. O consenso torna a "
        "seleção mais restritiva, sem garantir maior precisão ou redução de viés.",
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
        "Portal de Dados Abertos do TSE (BRASIL, 2018, 2022, 2026). Os arquivos foram filtrados para UF = RJ, "
        "1º turno, cargo = Governador e municípios de Niterói (código TSE 58653) e São Gonçalo.",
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
    add_bullet(
        doc,
        "Índice de Concentração HHI (concentration_index): ",
        "soma dos quadrados das proporções de votos válidos de todas as candidaturas na seção (HHI = Σ p_k², "
        "conforme HIRSCHMAN, 1964), variando de 1/K (dispersão máxima) a 1,0 (concentração total). Exemplo "
        "didático: duas candidaturas com 50% dos votos cada resultam em HHI = 0,50; uma candidatura com 100% "
        "resulta em HHI = 1. Esses exemplos são ilustrativos, não resultados do TSE.",
    )
    add_bullet(doc, "Variação histórica recente (delta_historico): ", "diferença HHI_2026 − HHI_2022 para a mesma chave município/zona/seção.")
    add_bullet(doc, "Variação histórica prévia (delta_historico_previo): ", "diferença HHI_2022 − HHI_2018, capturando a trajetória anterior da seção.")
    add_body(
        doc,
        "Das 3.346 seções registradas em 2026, 3.173 tinham correspondência em 2018 e 3.043 em 2022, "
        "resultando em 2.982 seções com série histórica completa nos três pleitos (89,1% de cobertura). "
        "As 364 seções sem histórico completo ficaram fora da modelagem e foram contabilizadas à parte, "
        "sem imputação artificial. Antes do treinamento dos modelos, os quatro atributos foram "
        "padronizados via z-score (StandardScaler, média zero e desvio-padrão unitário)."
    )

    add_heading_2(doc, "3.3 Modelos Comparados e Critério de Consenso")
    add_body(
        doc,
        "Aderência à ementa: O trabalho aplica Aprendizagem de Máquina, Introdução e Avaliação de Modelos e "
        "Técnicas de Visualização e Apresentação (HASTIE; TIBSHIRANI; FRIEDMAN, 2009; JAMES et al., 2021). "
        "A detecção de anomalias é o recorte escolhido dentro desses conteúdos; não se afirma que os três "
        "algoritmos tenham sido nominalmente ensinados em aula. Todos os detectores foram executados na "
        "biblioteca scikit-learn (PEDREGOSA et al., 2011), comparando mecanismos de isolamento, densidade "
        "local e fronteira de uma classe. As configurações publicadas são referências experimentais, sem "
        "otimização de hiperparâmetros. Isolation Forest e LOF utilizam contamination = 0,05; a One-Class "
        "SVM utiliza nu = 0,05, que não equivale a contamination nem garante a mesma proporção de alertas."
    )
    add_bullet(
        doc,
        "1. Isolation Forest (IF): ",
        "Proposto por Liu, Ting e Zhou (2008), usa 200 árvores aleatórias e random_state = 42 para particionar "
        "o espaço de atributos por cortes aleatórios. Pergunta didática: quantos cortes são necessários para "
        "separar uma observação? Observações isoladas com menor comprimento médio de caminho recebem maior "
        "atipicidade. Não depende de coordenadas geográficas nesta implementação.",
    )
    add_bullet(
        doc,
        "2. Local Outlier Factor (LOF): ",
        "Proposto por Breunig et al. (2000), com n_neighbors = 20, compara a densidade de alcançabilidade de "
        "cada observação com a de seus vizinhos no espaço dos indicadores padronizados. Pergunta didática: "
        "esta observação está em uma região menos densa que seus vizinhos? Vizinhança significa proximidade "
        "nos atributos, não no mapa. LOF é detector de anomalias, não algoritmo de agrupamento.",
    )
    add_bullet(
        doc,
        "3. One-Class SVM (OC-SVM): ",
        "Formulado por Schölkopf et al. (2001), com kernel RBF, nu = 0,05 e gamma = 'scale', estima uma "
        "fronteira para caracterizar a distribuição dos dados de ajuste. Pergunta didática: esta observação "
        "está fora da fronteira aprendida? Não emprega a comparação explícita de densidades locais do LOF. Nu "
        "controla o ajuste: sob as condições teóricas do método, relaciona-se a limites para erros de "
        "treinamento e vetores de suporte, não a uma taxa exata de alertas.",
    )
    add_body(
        doc,
        "O consenso é uma votação entre detectores. Consenso majoritário (≥2/3) inclui observações sinalizadas "
        "por dois ou três modelos; consenso unânime (3/3) é seu subconjunto sinalizado pelos três. O consenso "
        "não representa probabilidade de irregularidade nem validação independente. Em mapas com categorias "
        "exclusivas, exatamente 2/3 e 3/3 devem ser distinguidos. A redução do tamanho da lista é uma propriedade "
        "da regra de seleção, não evidência de maior correção dos alertas."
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

    add_heading_2(doc, "4.1 Validação na Simulação Controlada")
    add_body(
        doc,
        "A Tabela 1 e a Figura 1 registram os resultados publicados da simulação controlada (200 seções, "
        "10 alterações injetadas). O LOF atingiu F1 = 1,00 e ROC-AUC = 1,00, sem falsos positivos nem "
        "falsos negativos. O Isolation Forest teve F1 = 0,90 e ROC-AUC = 0,9995, com 1 falso positivo e "
        "1 falso negativo. A One-Class SVM ficou em F1 = 0,38, com 11 falsos positivos e 5 falsos negativos. "
        "A comparação vale apenas para esta simulação e estas configurações: não demonstra superioridade "
        "geral. A causa do desempenho da SVM não foi isolada experimentalmente."
    )

    t1_rows = []
    for _, r in synth_metrics.iterrows():
        is_cons = "Consenso" in str(r["model"])
        t1_rows.append([
            str(r["model"]),
            f"{r['accuracy']:.2f}",
            f"{r['precision']:.4f}",
            f"{r['recall']:.2f}",
            f"{r['f1_score']:.4f}",
            "-" if is_cons else f"{r['roc_auc']:.4f}",
            f"{int(r['type1_error_fp'])}",
            f"{int(r['type2_error_fn'])}",
        ])
    add_styled_table(
        doc,
        "Tabela 1 - Desempenho supervisionado dos modelos na simulação controlada (n = 200; 10 alterações). Nota: o ROC-AUC não é reportado para o Consenso por se basear em contagem discreta de votos pós-limiar, não em escore contínuo.",
        ["Modelo", "Acurácia", "Precisão", "Recall", "F1-Score", "ROC-AUC", "Erro Tipo I (FP)", "Erro Tipo II (FN)"],
        t1_rows,
        right_align_cols={1, 2, 3, 4, 5, 6, 7},
    )
    add_figure(
        doc,
        fig_dir / "fig1_benchmark_sintetico_modelos.png",
        "Figura 1 - Comparação de métricas de classificação e erros Tipo I/II no benchmark sintético controlado.",
        width_inches=6.2,
    )
    add_figure(
        doc,
        fig_dir / "fig2_mapa_sintetico_deteccao.png",
        "Figura 2 - Mapa espacial do cenário sintético controlado (Niterói e São Gonçalo) destacando os padrões injetados e a detecção por consenso.",
        width_inches=5.8,
    )
    add_body(
        doc,
        "A Figura 2 representa coordenadas sintéticas, sem associação a locais reais. Neste experimento, o "
        "consenso ≥2/3 identificou 9 das 10 alterações, com 1 falso positivo. O resultado não garante a "
        "redução de erros em dados eleitorais sem rótulos. As coordenadas são usadas para visualização; a "
        "distinção entre esse cenário e a base eleitoral deve permanecer explícita."
    )

    add_heading_2(doc, "4.2 Análise Descritiva e Evolução Histórica (Dados Reais TSE 2018–2026)")
    add_body(
        doc,
        "Nos dados oficiais de 2026 (Tabela 2), São Gonçalo concentra o maior volume eleitoral (2.019 seções "
        "e 440.784 votos válidos) e tem mediana de participação do candidato mais votado (59,80%) e de HHI "
        "(0,4773) acima das de Niterói (52,00% e 0,4400). A Tabela 3 e a Figura 3 mostram o aumento da "
        "concentração eleitoral nos dois municípios ao longo dos três pleitos: o HHI mediano praticamente "
        "dobrou entre 2018 e 2026, passando de 0,2298 para 0,4411 em Niterói (+0,2113 acumulado) e de 0,2228 "
        "para 0,4785 em São Gonçalo (+0,2557 acumulado). Esse dado justifica incluir a variação histórica "
        "no modelo, mas não estabelece a causa da mudança, já que o HHI depende da quantidade e da "
        "distribuição das candidaturas. A Tabela 2 usa a base principal e a Tabela 3 o subconjunto pareado. "
        "As colunas ΔHHI trazem medianas das diferenças por seção, não diferenças entre medianas; essas "
        "operações não são equivalentes."
    )

    add_styled_table(
        doc,
        "Tabela 2 - Estatísticas descritivas gerais das eleições de 2026 (1º turno, Governador) por município.",
        ["Município", "Seções", "Votos Válidos", "Brancos", "Nulos", "Mediana Share", "Mediana HHI", "Mediana ΔHHI (26–22)"],
        [
            ["NITERÓI", "1.327", "299.485", "12.006", "18.868", "0,5200", "0,4400", "+0,1136"],
            ["SÃO GONÇALO", "2.019", "440.784", "23.210", "35.728", "0,5980", "0,4773", "+0,0975"],
            ["TOTAL / CONJUNTO", "3.346", "740.269", "35.216", "54.596", "-", "-", "-"],
        ],
        right_align_cols={1, 2, 3, 4, 5, 6, 7},
    )

    add_styled_table(
        doc,
        "Tabela 3 - Evolução histórica do HHI mediano nas 2.982 seções pareadas em 2018, 2022 e 2026.",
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
        "Figura 3 - Evolução histórica do Índice Herfindahl-Hirschman (HHI) nas 2.982 seções pareadas de Niterói e São Gonçalo (2018–2026).",
        width_inches=5.9,
    )

    add_heading_2(doc, "4.3 Comparação dos Três Modelos e Consenso nos Dados Reais do TSE")
    add_body(
        doc,
        "A aplicação dos três modelos às 2.982 seções com histórico completo (Tabela 4) mostra diferenças "
        "claras de comportamento entre os algoritmos. O Isolation Forest seleciona 150 seções concentradas "
        "nos extremos de HHI (mediana de 0,5455 e participação mediana do líder de 69,08%). Já LOF e "
        "One-Class SVM sinalizam outras combinações de atributos por mecanismos distintos: densidade local "
        "no LOF e fronteira de uma classe na SVM (HHI mediano de 0,4704 e 0,4793). Combinando os três "
        "métodos, obtêm-se 131 seções em consenso majoritário (≥2/3, ou 4,39% da base) e 51 em consenso "
        "unânime (3/3, ou 1,71%), com HHI mediano de 0,5174 e participação mediana de 66,23%."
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
        "Tabela 4 - Resumo dos outliers sinalizados nos dados reais do TSE (n = 2.982 seções pareadas, contaminação = 5%).",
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
        "Tabela 5 - Concordância entre pares de modelos nos dados reais do TSE (Jaccard nos outliers e Spearman nos escores).",
        ["Par de Modelos", "Interseção", "União", "Jaccard", "Spearman (ρ)", "p-valor"],
        t5_rows,
        right_align_cols={1, 2, 3, 4, 5},
    )

    add_body(
        doc,
        "A Tabela 5 apresenta as concordâncias publicadas: Spearman ρ entre 0,494 e 0,637 (p < 0,001), "
        "Jaccard = 0,518 entre LOF e One-Class SVM (102 seções compartilhadas), Jaccard = 0,205 entre "
        "Isolation Forest e LOF e 0,365 entre Isolation Forest e One-Class SVM. Concordância e significância "
        "não validam a correção dos alertas. A variação nominal de 1%, 3% e 5% produziu 9, 32 e 51 seções em "
        "consenso unânime. Isso documenta sensibilidade, não comprova estabilidade do ranking. A variação "
        "altera limiares em IF/LOF e também o ajuste via nu na SVM. Estabilidade exigiria reamostragem e "
        "comparação de conjuntos top-k com tamanho fixo."
    )

    add_figure(
        doc,
        fig_dir / "fig4_dispersao_consenso_3modelos.png",
        "Figura 4 - Dispersão HHI (2026) versus variação histórica (2026–2022) nos dados reais do TSE, classificada pelo consenso dos três modelos.",
        width_inches=6.0,
    )
    add_figure(
        doc,
        fig_dir / "fig5_concordancia_sensibilidade.png",
        "Figura 5 - Concordância entre pares de modelos (A) e análise de sensibilidade à taxa de contaminação de 1%, 3% e 5% (B).",
        width_inches=6.2,
    )

    add_heading_2(doc, "4.4 Distribuição Geográfica por Zona Eleitoral e Locais de Votação Reais (TSE 2026)")
    add_body(
        doc,
        "A análise territorial foi conduzida em duas escalas complementares: (i) agregação pelas 11 zonas "
        "eleitorais do recorte (4 em Niterói e 7 em São Gonçalo - Tabela 6 e Figura 6); e (ii) geocodificação "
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
        "Tabela 6 - Distribuição dos indicadores e outliers de consenso por Zona Eleitoral (ordenado por % consenso ≥2/3).",
        ["Município", "Zona", "Seções", "HHI Mediano", "ΔHHI Mediano", "Consenso ≥2/3", "Unânime (3/3)"],
        t6_rows,
        right_align_cols={2, 3, 4, 5, 6},
    )

    add_figure(
        doc,
        fig_dir / "fig6_mapa_zonas_niteroi_sg.png",
        "Figura 6 - Mapa geográfico (centróides de referência das zonas eleitorais) e ranking da taxa de outliers de consenso em Niterói e São Gonçalo (TSE 2026).",
        width_inches=6.3,
    )
    add_figure(
        doc,
        fig_dir / "fig7_mapa_locais_reais_tse2026.png",
        "Figura 7 - Distribuição espacial dos 272 locais de votação reais geocodificados (endereços oficiais TSE 2026), destacando 35 locais com consenso unânime (3/3) e 47 com consenso de exatamente dois modelos (2/3).",
        width_inches=6.0,
    )
    add_body(
        doc,
        "O resultado territorial mais expressivo surge na comparação intraurbana em São Gonçalo: as Zonas "
        "132 (HHI mediano = 0,5073; 8,2% em consenso ≥2/3; 13 seções unânimes) e 133 (HHI mediano = 0,5254; "
        "7,7% em consenso ≥2/3; 10 seções unânimes) reúnem 23 das 28 seções unânimes de todo o município "
        "(82,1%), apresentando diferenças descritivas em relação a outras zonas como a Zona 68 (0,8% em "
        "consenso; zero unânimes) e a Zona 87 (1,1%; 1 unânime). Em Niterói, a distribuição é mais homogênea, "
        "com destaque moderado para as Zonas 72 (7,0%; 6 unânimes) e 144 (5,9%; 8 unânimes). Os 272 locais "
        "de votação reais podem ser explorados interativamente sobre camadas do Google Maps (com nome da "
        "escola, endereço, métricas e link direto para o Google Maps) na página HTML publicada no repositório "
        "do projeto: https://carlospe67.github.io/integridade-eleitoral-ia/projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html. "
        "Essas diferenças não identificam causas nem irregularidades. O ajuste foi global e pode refletir "
        "heterogeneidade legítima entre territórios. O mapa apenas visualiza resultados; não executa detecção "
        "espacial nem valida os alertas. Cobertura de geocodificação não equivale à comprovação da exatidão "
        "de todas as coordenadas."
    )

    add_heading_2(doc, "4.5 Limitações do Estudo e Considerações Éticas")
    add_body(
        doc,
        "Limitações: ausência de rótulos independentes na base eleitoral; uma única simulação publicada com "
        "semente 42, cuja taxa de alterações coincide com a configuração nominal de 5% e cujo vetor de "
        "atributos inclui taxa de comparecimento simulada (ausente no CSV real do TSE) sem reproduzir a "
        "colinearidade empírica observada na base real (r = +0,913 entre participação do líder e HHI; "
        "r = -0,579 entre os dois deltas históricos); parâmetros sem busca de melhor configuração; ajuste e "
        "avaliação exploratória na própria amostra; influência da oferta de candidaturas sobre o HHI; "
        "pareamento administrativo que não assegura estabilidade do eleitorado; 364 seções sem histórico "
        "completo; ajuste global sem controle automático das diferenças municipais ou zonais; incerteza da "
        "geocodificação. O gráfico de dispersão mostra apenas dois dos quatro atributos. Sem reamostragem, "
        "não se demonstrou estabilidade. Os resultados não são prova de ilícito nem certificação de "
        "normalidade. A procedência dos CSVs é verificada pelos metadados internos de ano, cargo e turno, "
        "além do nome dos arquivos."
    )

    # ==================== 5. CONCLUSÃO ====================
    add_heading_1(doc, "5. CONCLUSÃO")
    add_body(
        doc,
        "A conclusão principal é que isolamento, densidade local e fronteira de uma classe enxergam "
        "aspectos distintos nos mesmos quatro atributos. Na simulação publicada, LOF (F1 = 1,00) e "
        "Isolation Forest (F1 = 0,90) tiveram desempenho superior ao da One-Class SVM (F1 = 0,38), sem "
        "demonstrar superioridade geral. Na base eleitoral, o consenso majoritário reuniu 131 seções "
        "(4,39%) e o unânime, 51 (1,71%): são conjuntos exploratórios, não provas de irregularidade. "
        "O projeto atende à ementa pela aplicação e avaliação de aprendizagem de máquina e pela "
        "visualização dos resultados."
    )
    add_body(
        doc,
        "A distribuição geográfica publicada mostra heterogeneidade dos alertas, condicionada aos atributos, "
        "parâmetros e ajuste global. A suíte de testes automatizados (pytest) confirma 13/13 testes aprovados "
        "e os metadados internos dos CSVs do TSE foram conferidos quanto a ano, cargo e turno. Código e mapas "
        "estão públicos no repositório do projeto (PEREIRA, 2026): "
        "https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral. Trabalhos "
        "futuros: múltiplas sementes e tipos de alterações sintéticas, avaliação fora da amostra, análise de "
        "estabilidade por reamostragem, comparação de ajustes por território, conferência da geocodificação e "
        "incorporação de dados complementares. Essas etapas são propostas, não resultados já obtidos."
    )

    # ==================== 6. REFERÊNCIAS BIBLIOGRÁFICAS (ABNT) ====================
    add_heading_1(doc, "6. REFERÊNCIAS BIBLIOGRÁFICAS")
    # Cada referência é composta por segmentos (texto, bold, italic) conforme ABNT NBR 6023
    refs_abnt: list[list[tuple[str, bool, bool]]] = [
        [
            ("BRASIL. Tribunal Superior Eleitoral (TSE). ", False, False),
            ("Repositório de Dados Eleitorais: Resultados das Eleições 2018", True, False),
            (" - Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2018. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2018. Acesso em: 7 dez. 2026.", False, False),
        ],
        [
            ("BRASIL. Tribunal Superior Eleitoral (TSE). ", False, False),
            ("Repositório de Dados Eleitorais: Resultados das Eleições 2022", True, False),
            (" - Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2022. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2022. Acesso em: 7 dez. 2026.", False, False),
        ],
        [
            ("BRASIL. Tribunal Superior Eleitoral (TSE). ", False, False),
            ("Repositório de Dados Eleitorais: Resultados das Eleições 2026", True, False),
            (" - Votação por seção eleitoral (RJ). Brasília, DF: TSE, 2026. Disponível em: https://dadosabertos.tse.jus.br/dataset/resultados-2026. Acesso em: 7 dez. 2026.", False, False),
        ],
        [
            ("BREUNIG, M. M.; KRIEGEL, H.-P.; NG, R. T.; SANDER, J. LOF: Identifying Density-Based Local Outliers. In: ACM SIGMOD INTERNATIONAL CONFERENCE ON MANAGEMENT OF DATA, 2000, Dallas. ", False, False),
            ("Proceedings", True, False),
            (" [...]. New York: ACM, 2000. p. 93–104.", False, False),
        ],
        [
            ("HASTIE, T.; TIBSHIRANI, R.; FRIEDMAN, J. ", False, False),
            ("The Elements of Statistical Learning", True, False),
            (": Data Mining, Inference, and Prediction. 2. ed. New York: Springer, 2009.", False, False),
        ],
        [
            ("HIRSCHMAN, A. O. The Paternity of an Index. ", False, False),
            ("The American Economic Review", True, False),
            (", v. 54, n. 5, p. 761–762, 1964.", False, False),
        ],
        [
            ("JAMES, G.; WITTEN, D.; HASTIE, T.; TIBSHIRANI, R. ", False, False),
            ("An Introduction to Statistical Learning", True, False),
            (": with Applications in R. 2. ed. New York: Springer, 2021.", False, False),
        ],
        [
            ("LIU, F. T.; TING, K. M.; ZHOU, Z.-H. Isolation Forest. In: IEEE INTERNATIONAL CONFERENCE ON DATA MINING (ICDM), 8., 2008, Pisa. ", False, False),
            ("Proceedings", True, False),
            (" [...]. Piscataway: IEEE, 2008. p. 413–422.", False, False),
        ],
        [
            ("PEDREGOSA, F. et al. Scikit-learn: Machine Learning in Python. ", False, False),
            ("Journal of Machine Learning Research", True, False),
            (", v. 12, p. 2825–2830, 2011.", False, False),
        ],
        [
            ("PEREIRA, C. A. ", False, False),
            ("Integridade Eleitoral e Detecção de Anomalias com IA", True, False),
            (": repositório de código-fonte, dados sintéticos e mapas interativos HTML. Niterói: GitHub, 2026. Disponível em: https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral. Acesso em: 8 dez. 2026.", False, False),
        ],
        [
            ("SCHÖLKOPF, B.; PLATT, J. C.; SHAWE-TAYLOR, J.; SMOLA, A. J.; WILLIAMSON, R. C. Estimating the Support of a High-Dimensional Distribution. ", False, False),
            ("Neural Computation", True, False),
            (", v. 13, n. 7, p. 1443–1471, 2001.", False, False),
        ],
    ]
    for segments in refs_abnt:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.left_indent = Cm(0.0)
        for text_seg, is_bold, is_italic in segments:
            r = p.add_run(text_seg)
            r.bold = is_bold
            r.italic = is_italic
            r.font.name = "Arial"
            r.font.size = Pt(10)
            r.font.color.rgb = DARK

    out_docx = rel_dir / "Relatorio_Final_IA_Carlos_Augusto_Pereira.docx"
    doc.save(str(out_docx))
    print(f"Relatório DOCX gerado com sucesso em: {out_docx} (Resumo: {n_words} palavras)")
    return out_docx


if __name__ == "__main__":
    build_report()
