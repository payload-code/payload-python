import io
import json
from unittest.mock import Mock, patch

import pytest

import payload as pl


def _response(data):
    return Mock(status_code=200, text=json.dumps(data))


@pytest.mark.parametrize(
    'Object, endpoint',
    [
        (pl.Dispute, '/disputes'),
        (pl.DisputeStage, '/dispute_stages'),
        (pl.DisputeResponse, '/dispute_responses'),
        (pl.DisputeAttachment, '/dispute_attachments'),
    ],
)
def test_dispute_endpoints(Object, endpoint):
    assert Object.__spec__['endpoint'] == endpoint


def test_dispute_get_maps_nested_objects():
    data = {
        'object': 'dispute',
        'id': 'dsp_1',
        'status': 'open',
        'stages': [{'object': 'dispute_stage', 'id': 'dst_1', 'type': 'open'}],
        'responses': [
            {
                'object': 'dispute_response',
                'id': 'drs_1',
                'attachments': [{'object': 'dispute_attachment', 'id': 'fl_1'}],
            }
        ],
    }

    with patch('requests.get', return_value=_response(data)) as mock_get:
        dispute = pl.Dispute.get('dsp_1')

    assert mock_get.call_args.args[0].endswith('disputes/dsp_1')
    assert isinstance(dispute, pl.Dispute)
    assert isinstance(dispute.stages[0], pl.DisputeStage)
    assert isinstance(dispute.responses[0], pl.DisputeResponse)
    assert isinstance(dispute.responses[0].attachments[0], pl.DisputeAttachment)


def test_dispute_forfeit_via_update():
    dispute = pl.Dispute(id='dsp_2', status='open')
    updated = {'object': 'dispute', 'id': 'dsp_2', 'status': 'forfeited'}

    with patch('requests.put', return_value=_response(updated)) as mock_put:
        dispute.update(status='forfeited')

    assert mock_put.call_args.args[0].endswith('disputes/dsp_2')
    assert mock_put.call_args.kwargs['json'] == {'status': 'forfeited'}
    assert dispute.status == 'forfeited'


def test_dispute_response_create_with_data_uri():
    attachment = {
        'file': {'data_uri': 'data:application/pdf;base64,JVBERi0xLjQ=', 'filename': 'receipt.pdf'}
    }
    created = {'object': 'dispute_response', 'id': 'drs_1', 'dispute_id': 'dsp_3'}

    with patch('requests.post', return_value=_response(created)) as mock_post:
        response = pl.DisputeResponse.create(dispute_id='dsp_3', attachments=[attachment])

    kwargs = mock_post.call_args.kwargs
    assert mock_post.call_args.args[0].endswith('dispute_responses')
    assert kwargs['json'] == {'dispute_id': 'dsp_3', 'attachments': [attachment]}
    assert isinstance(response, pl.DisputeResponse)


def test_dispute_response_create_uploads_attachments():
    evidence = io.BytesIO(b'%PDF-1.4')
    evidence.name = 'receipt.pdf'
    created = {'object': 'dispute_response', 'id': 'drs_2', 'dispute_id': 'dsp_3'}

    with patch('requests.post', return_value=_response(created)) as mock_post:
        response = pl.DisputeResponse.create(
            dispute_id='dsp_3', attachments=[pl.DisputeAttachment(file=evidence)]
        )

    kwargs = mock_post.call_args.kwargs
    assert mock_post.call_args.args[0].endswith('dispute_responses')
    assert kwargs['files'] == {'attachments[0][file]': evidence}
    assert kwargs['data']['dispute_id'] == 'dsp_3'
    assert isinstance(response, pl.DisputeResponse)
