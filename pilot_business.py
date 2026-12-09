"""Prepare and verify a local customer response draft through the AERM Control Plane."""
import json

from pilot_draft import draft_pilot


def business_pilot():
    return draft_pilot(
        'business', 'customer-reply-draft.json',
        {
            'subject': 'Suivi de votre demande',
            'body': (
                'Bonjour, nous avons bien reçu votre demande. '
                'Notre équipe va l’examiner et reviendra vers vous avec les prochaines étapes.'
            ),
        },
        execution_detail='Local customer reply draft created',
        verification_detail='Local draft reread and verified',
    )


if __name__ == '__main__':
    print(json.dumps(business_pilot(), ensure_ascii=False, indent=2))
