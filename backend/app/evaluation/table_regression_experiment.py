import argparse
import json
import re
import time
from pathlib import Path
from backend.app.rag import answer_question

EVALUATION_DIR = Path(__file__).resolve().parent
DATASET_PATH = EVALUATION_DIR / 'evaluation_dataset.json'
DATASET_DOCUMENT_ID = '38eef68c88ea4b2d881d3b3969f27aa4'
DOCUMENTS = {
    'baseline': '717f39e24a74403c804d47d69af28a37',
    'table': 'attn_tables_v3',
}


def run_experiment(mode):
    document_id = DOCUMENTS[mode]
    output = EVALUATION_DIR / f'regression_{mode}_v3.json'
    if output.exists():
        raise FileExistsError(f'{output} already exists. Rename it before rerunning.')
    dataset = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    dataset = [item for item in dataset if item['document_id'] == DATASET_DOCUMENT_ID]
    if len(dataset) != 15:
        raise ValueError(f'Expected 15 questions, found {len(dataset)}. Check dataset.')
    records = []
    print(f'REGRESSION: {mode} | {document_id} | {len(dataset)} questions')
    for number, case in enumerate(dataset, 1):
        question = case['question']
        print('\n' + '=' * 65)
        print(f'QUESTION {number}: {question}')
        start = time.perf_counter()
        record = {'question_number': number, 'question': question,
                  'test_case': case, 'document_id': document_id}
        try:
            result = answer_question(question, document_id, retrieval_method='hybrid')
            answer = result['answer']
            record.update({
                'answer': answer, 'sources': result.get('sources', []),
                'context': result.get('context', ''),
                'retrieved_chunks': result.get('retrieved_chunks', []),
                'numeric_evidence': result.get('numeric_evidence', []),
                'numeric_validation': result.get('numeric_validation'),
                'numeric_resolution': result.get('numeric_resolution'),
                'inline_citation_pages': [int(p) for p in re.findall(r'\[Page\s+(\d+)(?:\s*\|[^\]]*)?\]', answer, re.I)],
                'status': 'success',
            })
        except Exception as error:
            record.update(answer=None, status='failed', error=str(error), sources=[], inline_citation_pages=[])
        record['response_time_seconds'] = round(time.perf_counter() - start, 3)
        records.append(record)
        print('ANSWER:', record['answer'])
        print('SOURCES:', record['sources'])
        print('VALIDATION:', record.get('numeric_validation'))
        print('INLINE CITATIONS:', record['inline_citation_pages'])
        print('TIME:', record['response_time_seconds'], 's')
        if record['status'] == 'failed':
            print('ERROR:', record['error'])
        temp = output.with_suffix('.tmp')
        temp.write_text(json.dumps(records, indent=4, ensure_ascii=False), encoding='utf-8')
        temp.replace(output)
    successful = [r for r in records if r['status'] == 'success']
    print('\n' + '=' * 65)
    print('EXPERIMENT SUMMARY:', mode)
    print('Completed without exceptions:', len(successful), '/', len(records))
    print('Answers containing inline citations:', sum(bool(r['inline_citation_pages']) for r in successful))
    print('Average wall time (all attempts):', round(sum(r['response_time_seconds'] for r in records) / len(records), 2), 's')
    print('Accuracy requires manual review; success is not correctness.')
    print('Saved to:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=DOCUMENTS, required=True)
    args = parser.parse_args()
    run_experiment(args.mode)
