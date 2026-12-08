"""Gera o Pré-Projeto (2 a 3 páginas) em DOCX no formato institucional da UFF."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Inches, Pt, RGBColor


NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK = RGBColor(0x22, 0x22, 0x22)


def add_section(doc: Document, title: str, body: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Arial"
    r.font.size = Pt(11.5)
    r.font.color.rgb = NAVY

    pb = doc.add_paragraph()
    pb.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pb.paragraph_format.space_after = Pt(5)
    pb.paragraph_format.line_spacing = 1.2
    pb.paragraph_format.first_line_indent = Cm(1.0)
    rb = pb.add_run(body)
    rb.font.name = "Arial"
    rb.font.size = Pt(10.5)
    rb.font.color.rgb = DARK


def add_bullet(doc: Document, bold: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    rb = p.add_run(bold)
    rb.bold = True
    rb.font.name = "Arial"
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK


def build_pre_projeto() -> Path:
    project_root = Path(r"d:\TD_Mitre\projeto de IA\ai-course\projeto_eleitoral")
    rel_dir = project_root / "relatorio"
    logo_path = rel_dir / "logo_uff.png"

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(2.3)
        sec.right_margin = Cm(2.3)

    # Cabeçalho no estilo exato do documento-modelo do aluno
    p_hdr = doc.add_paragraph()
    p_hdr.paragraph_format.space_after = Pt(6)
    p_hdr.add_run().add_picture(str(logo_path), width=Inches(1.15))

    for line in [
        "UNIVERSIDADE FEDERAL FLUMINENSE",
        "ESCOLA DE ENGENHARIA",
        "DOUTORADO PROFISSIONAL EM MONTAGEM INDUSTRIAL",
        "DISCIPLINA: INTELIGÊNCIA ARTIFICIAL - FUNDAMENTOS E APLICAÇÕES",
        "NOME DO ALUNO: CARLOS AUGUSTO PEREIRA",
        "PROFESSOR: JOÃO FELIPE MITRE",
        "PRÉ-PROJETO DA DISCIPLINA - DEZEMBRO DE 2026",
        "REPOSITÓRIO GITHUB: https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral",
    ]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1.5)
        r = p.add_run(line)
        r.bold = True
        r.font.name = "Arial"
        r.font.size = Pt(10)
        r.font.color.rgb = DARK

    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_before = Pt(12)
    p_t.paragraph_format.space_after = Pt(8)
    rt = p_t.add_run(
        "Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção (Niterói e São Gonçalo - RJ)"
    )
    rt.bold = True
    rt.font.name = "Arial"
    rt.font.size = Pt(13)
    rt.font.color.rgb = NAVY

    add_section(
        doc,
        "1. Definição do Problema",
        "Comparar o comportamento de modelos de aprendizado de máquina não supervisionado em Python para "
        "identificar padrões estatísticos atípicos - caracterizados por alta concentração de votos e saltos "
        "históricos abruptos - em resultados eleitorais agregados por seção para Governador (1º turno) nos "
        "municípios de Niterói e São Gonçalo (RJ), integrando os ciclos de 2018, 2022 e 2026.",
    )

    add_section(
        doc,
        "2. Justificativa Técnica e Prática",
        "Somente no recorte Niterói–São Gonçalo, o 1º turno para Governador envolve 3.346 seções eleitorais e "
        "mais de 740 mil votos válidos, inviabilizando auditorias manuais uniformes. O recorte permite estudar "
        "algoritmos de aprendizagem de máquina, avaliação de modelos e visualização, em aderência temática à "
        "ementa. Os escores são exploratórios: não validam auditorias nem comprovam ilícitos.",
    )

    add_section(
        doc,
        "3. Origem dos Dados",
        "Serão utilizadas duas bases complementares, mantidas estritamente separadas: (a) bases oficiais do "
        "Portal de Dados Abertos do TSE para votação por seção no RJ em 2018, 2022 e 2026; e (b) uma base "
        "sintética controlada com 200 seções (10 anômalas injetadas com gabarito conhecido), usada para "
        "validação supervisionada dos detectores antes da aplicação aos dados oficiais.",
    )

    add_section(
        doc,
        "4. Pré-Processamento e Engenharia de Atributos",
        "Os CSVs estaduais do TSE são lidos em blocos (250 mil linhas), filtrados para 1º turno, Governador, "
        "Niterói e São Gonçalo, com separação explícita de votos válidos versus brancos (código 95) e nulos "
        "(código 96). As seções são pareadas nos três pleitos pela chave (CD_MUNICIPIO, NR_ZONA, NR_SECAO), "
        "construindo-se quatro atributos padronizados via StandardScaler: participação do candidato líder "
        "(share_candidate), Índice Herfindahl-Hirschman (HHI em 2026), ΔHHI (2026–2022) e ΔHHI prévio (2022–2018). "
        "Seções sem histórico completo ficam fora do modelo sem imputação artificial.",
    )

    p_m = doc.add_paragraph()
    p_m.paragraph_format.space_before = Pt(10)
    p_m.paragraph_format.space_after = Pt(3)
    p_m.paragraph_format.keep_with_next = True
    rm = p_m.add_run("5. Modelos Avaliados e Critério de Consenso")
    rm.bold = True
    rm.font.name = "Arial"
    rm.font.size = Pt(11.5)
    rm.font.color.rgb = NAVY

    add_bullet(doc, "Isolation Forest (IF): ", "particionamento recursivo por 200 árvores aleatórias (contaminação = 5%), isolando observações por cortes aleatórios.")
    add_bullet(doc, "Local Outlier Factor (LOF): ", "densidade local com k = 20 vizinhos, comparando densidades no espaço de atributos, não vizinhança geográfica nem agrupamentos.")
    add_bullet(doc, "One-Class SVM (kernel RBF): ", "fronteira de uma classe (nu = 0,05, gamma = 'scale'). Nu não equivale a contamination e não garante exatamente 5% de alertas.")
    add_bullet(doc, "Consenso entre modelos: ", "combinação por maioria (≥2 de 3) e consenso unânime (3 de 3) como regra de seleção mais restritiva, sem garantia de maior precisão nos dados sem rótulos.")

    add_section(
        doc,
        "6. Métricas de Avaliação e Interpretação",
        "No benchmark sintético serão avaliadas Acurácia, Precisão, Recall, F1-Score, ROC-AUC, Erro Tipo I "
        "(falsos positivos) e Erro Tipo II (falsos negativos). Nos dados reais do TSE (sem rótulo verdadeiro), "
        "a comparação utilizará similaridade de Jaccard entre os conjuntos de outliers, correlação de postos "
        "de Spearman entre escores, análise de sensibilidade (configuração nominal em 1%, 3% e 5%, alterando "
        "contamination em IF/LOF e nu na SVM) e agregação geográfica por Zona Eleitoral em Niterói e São Gonçalo.",
    )

    add_section(
        doc,
        "7. Limitações Esperadas e Repositório Público",
        "O pareamento histórico está sujeito a rezoneamentos e alterações na numeração de seções; o nível do "
        "HHI varia conforme o número de candidaturas competitivas em cada eleição; os CSVs oficiais de votação "
        "por seção não fornecem taxa de comparecimento/abstenção (as posições geográficas dos 283 locais de "
        "votação são obtidas via geocodificação dos endereços oficiais do TSE); e os resultados têm caráter "
        "exclusivamente estatístico e exploratório. Todo o código-fonte e o mapa interativo HTML estão "
        "disponíveis em https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral. "
        "A comparação é restrita ao cenário e às configurações escolhidas, sem superioridade geral. Concordância "
        "não é acurácia; sensibilidade não demonstra estabilidade. O ajuste é global, sem controle automático das "
        "diferenças territoriais. A mesma chave administrativa não garante o mesmo eleitorado. A procedência dos "
        "CSVs deve ser verificada pelos metadados internos de ano, cargo e turno.",
    )

    out_docx = rel_dir / "Pre_Projeto_IA_Carlos_Augusto_Pereira.docx"
    doc.save(str(out_docx))
    print(f"Pré-Projeto DOCX gerado em: {out_docx}")
    return out_docx


if __name__ == "__main__":
    build_pre_projeto()
