"""
Management command to vectorize all PDFs in the Research Papers folder and push to Zilliz Cloud.

Usage: python manage.py vectorize_research_papers
"""
import os
import json
import logging
from pathlib import Path
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Vectorize all PDFs in the Research Papers folder and push to Zilliz Cloud"

    def add_arguments(self, parser):
        parser.add_argument(
            '--collection',
            type=str,
            default='research_papers',
            help='Zilliz collection name (default: research_papers)'
        )
        parser.add_argument(
            '--chunk-size',
            type=int,
            default=500,
            help='Chunk size for text splitting (default: 500)'
        )
        parser.add_argument(
            '--overlap',
            type=int,
            default=50,
            help='Chunk overlap (default: 50)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=== RESEARCH PAPERS VECTORIZATION TO ZILLIZ CLOUD ===\n"))

        # Import services
        try:
            import fitz  # PyMuPDF
            from services.rag_pipeline.zilliz_client import zilliz
            from services.rag_pipeline.embedder import embedder
            from services.indexing.chunker import chunk_text
            from services.indexing.contextual import contextualize_chunks_batch
        except ImportError as e:
            raise CommandError(f"Failed to import required services: {e}")

        # Connect to Zilliz
        self.stdout.write("1. Connecting to Zilliz Cloud...")
        if not zilliz.connect():
            raise CommandError("Failed to connect to Zilliz Cloud. Check your ZILLIZ_URI and ZILLIZ_TOKEN.")
        self.stdout.write(self.style.SUCCESS("   ✅ Connected to Zilliz Cloud\n"))

        # Find Research Papers folder
        self.stdout.write("2. Locating Research Papers folder...")
        project_root = Path(settings.BASE_DIR).parent
        research_papers_dir = project_root / "Research Papers"
        
        if not research_papers_dir.exists():
            raise CommandError(f"Research Papers folder not found at: {research_papers_dir}")
        
        pdf_files = list(research_papers_dir.glob("*.pdf"))
        if not pdf_files:
            self.stdout.write(self.style.WARNING("   No PDF files found in Research Papers folder."))
            return
        
        self.stdout.write(self.style.SUCCESS(f"   ✅ Found {len(pdf_files)} PDF files\n"))

        # Process each PDF
        collection_name = options['collection']
        chunk_size = options['chunk_size']
        overlap = options['overlap']
        
        self.stdout.write(f"3. Processing PDFs (chunk_size={chunk_size}, overlap={overlap})...\n")
        
        total_processed = 0
        total_chunks = 0
        failed_files = []

        for idx, pdf_path in enumerate(pdf_files, 1):
            self.stdout.write(f"   [{idx}/{len(pdf_files)}] Processing: {pdf_path.name}")
            try:
                # Read PDF bytes
                pdf_bytes = pdf_path.read_bytes()
                
                # Extract text
                text = self.extract_text_from_pdf(pdf_bytes, fitz)
                if not text.strip():
                    self.stdout.write(self.style.WARNING(f"      ⚠️  Skipped (empty or scanned PDF)\n"))
                    failed_files.append((pdf_path.name, "Empty PDF"))
                    continue
                
                self.stdout.write(f"      Extracted {len(text)} characters")
                
                # Chunk text
                chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
                self.stdout.write(f"      Created {len(chunks)} chunks")
                
                if not chunks:
                    self.stdout.write(self.style.WARNING(f"      ⚠️  Skipped (no chunks)\n"))
                    failed_files.append((pdf_path.name, "No chunks created"))
                    continue
                
                # Contextualize chunks
                self.stdout.write(f"      Contextualizing chunks...")
                try:
                    import asyncio
                    contextualized_chunks = asyncio.get_event_loop().run_until_complete(
                        contextualize_chunks_batch(
                            chunks=chunks,
                            document_title=pdf_path.stem,
                            max_chunks=50,
                        )
                    )
                except Exception:
                    # If contextualization fails, use raw chunks
                    contextualized_chunks = chunks
                
                # Embed chunks
                self.stdout.write(f"      Embedding {len(contextualized_chunks)} chunks...")
                embeddings = asyncio.get_event_loop().run_until_complete(
                    embedder.aembed_batch(contextualized_chunks)
                )
                
                # Prepare entities for Zilliz
                zilliz_entities = []
                for i, (chunk_text_item, embedding) in enumerate(zip(chunks, embeddings)):
                    zilliz_entities.append({
                        "doc_id": f"{pdf_path.stem}_chunk_{i}",
                        "document_id": str(pdf_path.stem),
                        "content": chunk_text_item,
                        "chunk_index": i,
                        "level": 0,
                        "parent_id": "",
                        "embedding": embedding,
                        "meta_json": json.dumps({
                            "source_file": pdf_path.name,
                            "source_path": str(pdf_path),
                            "processed_at": datetime.now().isoformat(),
                            "total_chunks": len(chunks),
                        }),
                        "created_at": datetime.now().isoformat()
                    })
                
                # Insert to Zilliz
                if zilliz_entities:
                    success = zilliz.insert(zilliz_entities)
                    if success:
                        total_chunks += len(zilliz_entities)
                        self.stdout.write(self.style.SUCCESS(f"      ✅ Pushed {len(zilliz_entities)} chunks to Zilliz\n"))
                    else:
                        self.stdout.write(self.style.WARNING(f"      ⚠️  Failed to insert to Zilliz\n"))
                        failed_files.append((pdf_path.name, "Zilliz insert failed"))
                
                total_processed += 1
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"      ❌ Error: {str(e)}\n"))
                failed_files.append((pdf_path.name, str(e)))
                logger.exception(f"Failed to process {pdf_path.name}")

        # Summary
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS("\n=== VECTORIZATION COMPLETE ===\n"))
        self.stdout.write(f"Total PDFs processed: {total_processed}/{len(pdf_files)}")
        self.stdout.write(f"Total chunks vectorized: {total_chunks}")
        
        if failed_files:
            self.stdout.write(self.style.WARNING(f"\nFailed files ({len(failed_files)}):"))
            for filename, error in failed_files:
                self.stdout.write(f"  - {filename}: {error}")
        
        self.stdout.write("")

    def extract_text_from_pdf(self, pdf_bytes: bytes, fitz) -> str:
        """Extract text from PDF bytes."""
        import re
        
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        
        for page_num, page in enumerate(doc):
            text = page.get_text(
                "text",
                sort=True,
                flags=fitz.TEXT_DEHYPHENATE | fitz.TEXT_PRESERVE_LIGATURES,
            )
            if text.strip():
                full_text += f"\n[Page {page_num + 1}]\n{text}"
        
        doc.close()
        
        # Clean text
        full_text = full_text.replace("\x00", "")
        full_text = full_text.encode("utf-8", errors="ignore").decode("utf-8")
        full_text = re.sub(r"\s+", " ", full_text)
        
        return full_text.strip()
