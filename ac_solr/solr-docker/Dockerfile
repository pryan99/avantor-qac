# Use specific version for stability
FROM solr:9.9

# Switch to root to set up directories with correct permissions
USER root

# Create empty data directory with proper permissions
# This is just for permissions, adds ~0 bytes to image size
RUN mkdir -p /var/solr/data && \
    chown -R solr:solr /var/solr/data && \
    chmod 775 /var/solr/data

# Copy configs into the image (once stable)
# Note: During development, docker-compose overrides this with volume mount
COPY configs/queries /opt/solr/server/solr/configsets/queries

# Fix permissions on copied configs
RUN chown -R solr:solr /opt/solr/server/solr/configsets/queries

# Switch back to solr user for security
USER solr

# Set working directory
WORKDIR /opt/solr

# Use the standard Solr foreground command
CMD ["solr-foreground"]
