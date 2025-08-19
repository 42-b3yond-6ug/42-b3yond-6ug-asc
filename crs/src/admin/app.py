from flask import Flask, request, jsonify
from sqlalchemy.exc import SQLAlchemyError
from model.db import get_engine, Resource, BaselinePoV, ProjectConfig
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import Session as ORM_Session

app = Flask(__name__)
# Session = sessionmaker(bind=get_engine())
# session = Session()

print("[+] Sessiont added. Admin API is up and running!")


@app.route('/_health', methods=['GET'])
def health_check():
    with ORM_Session(get_engine()) as session:
        try:
            # Perform a simple database query to check connection
            resources = session.query(Resource).all()
            return jsonify({'status': 'healthy'}), 200
        except SQLAlchemyError as e:
            return jsonify({'status': 'unhealthy', 'error': str(e)}), 500


@app.route('/projectconfig', methods=['POST'])
def add_project_config():
    with ORM_Session(get_engine()) as session:
        data = request.get_json()
        try:
            new_config = ProjectConfig(
                cp_name=data['cp_name'],
                language=data['language'],
                cp_sources=data['cp_sources'],
                docker_image=data['docker_image'],
                sanitizers=data['sanitizers'],
                harnesses=data['harnesses']
            )
            session.add(new_config)
            session.commit()
            return jsonify({'message': 'New project configuration added successfully!'}), 201
        except Exception as e:
            session.rollback()
            return jsonify({'error': str(e)}), 400


@app.route('/projectconfig', methods=['GET'])
def get_first_project_config():
    with ORM_Session(get_engine()) as session:
        project_config = session.query(ProjectConfig).first()
        if project_config:
            return jsonify({
                'cp_name': project_config.cp_name,
                'language': project_config.language,
                'cp_sources': project_config.cp_sources,
                'docker_image': project_config.docker_image,
                'sanitizers': project_config.sanitizers,
                'harnesses': project_config.harnesses
            }), 200
        else:
            return jsonify({'message': 'No project configuration found'}), 404


@app.route('/resources', methods=['GET'])
def get_resources():
    with ORM_Session(get_engine()) as session:
        try:
            resources = session.query(Resource).all()
            return jsonify([{'ResID': res.ResID, 'NumCPU': res.NumCPU, 'GBMemory': res.GBMemory, 'GBDisk': res.GBDisk, 'NumRunningJobs': res.NumRunningJobs, 'Desc': res.Desc} for res in resources])
        except SQLAlchemyError as e:
            return jsonify({'error': str(e)}), 500


@app.route('/resources', methods=['POST'])
def add_resource():
    with ORM_Session(get_engine()) as session:
        data = request.get_json()
        try:
            resource = Resource(**data)
            session.add(resource)
            session.commit()
            return jsonify({'message': 'Resource added successfully!'}), 201
        except SQLAlchemyError as e:
            session.rollback()
            return jsonify({'error': str(e)}), 400


@app.route('/resources/<int:res_id>', methods=['PUT'])
def update_resource(res_id):
    with ORM_Session(get_engine()) as session:
        data = request.get_json()
        try:
            resource = session.query(Resource).filter_by(ResID=res_id).first()
            if resource:
                for key, value in data.items():
                    setattr(resource, key, value)
                session.commit()
                return jsonify({'message': 'Resource updated successfully!'}), 200
            else:
                return jsonify({'message': 'Resource not found'}), 404
        except SQLAlchemyError as e:
            session.rollback()
            return jsonify({'error': str(e)}), 400


@app.route('/bselinepov', methods=['GET'])
def get_bselinepov():
    with ORM_Session(get_engine()) as session:
        filename = request.args.get('filename')
        cp_name = request.args.get('cp_name')
        harness_name = request.args.get('harness_name')
        result = session.query(BaselinePoV).filter(
            BaselinePoV.filename == filename,
            BaselinePoV.cp_name == cp_name,
            BaselinePoV.harness_name == harness_name
        ).first()
        return jsonify({'id': result.id if result else 0})


@app.route('/bselinepov', methods=['POST'])
def add_bselinepov():
    with ORM_Session(get_engine()) as session:
        data = request.get_json()
        try:
            existing_record = session.query(BaselinePoV).filter(
                BaselinePoV.filename == data['filename'],
                BaselinePoV.cp_name == data['cp_name']
            ).first()

            if existing_record:
                return jsonify({'message': 'BselinePoV already exists!', 'id': existing_record.id}), 200

            new_bselinepov = BaselinePoV(**data)
            session.add(new_bselinepov)
            session.commit()
            return jsonify({'message': 'BselinePoV added successfully!', 'id': new_bselinepov.id}), 201
        except Exception as e:
            session.rollback()
            return jsonify({'error': str(e)}), 400


@app.route('/bselinepov/<int:id>', methods=['PUT'])
def update_bselinepov(id):
    with ORM_Session(get_engine()) as session:
        data = request.get_json()
        try:
            bselinepov = session.query(BaselinePoV).filter_by(id=id).first()
            if not bselinepov:
                return jsonify({'message': 'BselinePoV not found'}), 404
            for key, value in data.items():
                if hasattr(bselinepov, key):
                    setattr(bselinepov, key, value)
            session.commit()
            return jsonify({'message': 'BselinePoV updated successfully'}), 200
        except Exception as e:
            session.rollback()
            return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    app.run(host="0.0.0.0", debug=False)
