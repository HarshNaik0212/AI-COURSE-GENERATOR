"""
Verify research papers in Zilliz Cloud.

Usage: python manage.py verify_research_papers
"""
import json
from django.core.management.base import BaseCommand, CommandError
from services.rag_pipeline.zilliz_client import zilliz


class Command(BaseCommand):
    help = "Verify research papers vectorized in Zilliz Cloud"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=== VERIFYING RESEARCH PAPERS IN ZILLIZ CLOUD ===\n"))

        # Connect
        if not zilliz.connect():
            raise CommandError("Failed to connect to Zilliz Cloud")
        self.stdout.write("✅ Connected to Zilliz Cloud\n")

        collection = zilliz._collection
        
        # Get collection stats
        total_entities = collection.num_entities
        
        self.stdout.write(f"Collection: {zilliz.collection_name}")
        self.stdout.write(f"Total entities in collection: {total_entities}\n")

        # Query to find research papers chunks
        # Search for metadata containing "Research Papers"
        try:
            # Count research paper chunks by querying with a wildcard filter
            # Since we stored source_file in meta_json, we can check
            results = collection.query(
                expr="level == 0",
                output_fields=["doc_id", "document_id", "content", "meta_json", "chunk_index"],
                limit=1000
            )
            
            # Filter for research papers
            research_chunks = []
            for r in results:
                meta = r.get('meta_json', '{}')
                try:
                    meta_dict = json.loads(meta) if meta else {}
                    # Check if it's a research paper by source_file or source_path
                    source_path = meta_dict.get('source_path', '')
                    source_file = meta_dict.get('source_file', '')
                    if source_file or 'Research Papers' in source_path:
                        research_chunks.append(r)
                except:
                    pass
            
            self.stdout.write(self.style.SUCCESS(f"✅ Found {len(research_chunks)} research paper chunks in Zilliz\n"))
            
            # Show first few results to debug
            if results:
                self.stdout.write(f"\nFirst 5 results in collection:")
                for i, r in enumerate(results[:5]):
                    self.stdout.write(f"\n  Result {i+1}:")
                    self.stdout.write(f"    doc_id: {r.get('doc_id')}")
                    self.stdout.write(f"    document_id: {r.get('document_id')}")
                    self.stdout.write(f"    meta_json: {r.get('meta_json', '')[:200]}")
                    self.stdout.write(f"    chunk_index: {r.get('chunk_index')}")
            
            # Group by source file
            from collections import Counter
            source_counts = Counter()
            for chunk in research_chunks:
                meta = json.loads(chunk.get('meta_json', '{}'))
                source_file = meta.get('source_file', 'unknown')
                source_counts[source_file] += 1
            
            self.stdout.write("Chunks per file:")
            for source, count in sorted(source_counts.items()):
                self.stdout.write(f"  - {source}: {count} chunks")
            
            # Show sample
            if research_chunks:
                sample = research_chunks[0]
                self.stdout.write(f"\nSample chunk:")
                self.stdout.write(f"  doc_id: {sample.get('doc_id')}")
                self.stdout.write(f"  content: {sample.get('content', '')[:100]}...")
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error: {e}"))
