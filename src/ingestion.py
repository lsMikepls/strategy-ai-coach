from pypdf import PdfReader

def extract_text_from_pdf(pdf_file):
    """
    Takes a PDF file (or file-like object from Streamlit) 
    and returns a single string of text.
    """
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content + "\n"
    return text